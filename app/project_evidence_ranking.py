"""Review-only context ranking and repeat detection for project mention candidates.

No entity-resolution assertions or factual verification are made here. Scores
represent deterministic sorting hints, *not* truth/confidence probabilities.
The original candidate source pointers and evidence_status are preserved.
"""
from __future__ import annotations

import csv
from difflib import SequenceMatcher
from io import StringIO
import re
from typing import Any, Mapping, Sequence

_STOP_NAME = {
    "mine", "mines", "mining", "project", "projects", "facility", "plant",
    "underground", "open", "pit", "processing", "refinery", "smelter",
    "the", "and", "of", "at", "north", "south", "east", "west",
}


def _words(value: object) -> list[str]:
    return re.findall(r"[^\W_]+", str(value or "").casefold(), flags=re.UNICODE)


def _phrase_position(text: str, phrase: str) -> int:
    terms = _words(phrase)
    if not terms:
        return -1
    pat = r"(?<!\w)" + r"[\W_]+".join(map(re.escape, terms)) + r"(?!\w)"
    m = re.search(pat, text.casefold())
    return m.start() if m else -1


def _values(record: Mapping[str, Any], key: str) -> list[str]:
    value = record.get(key)
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple, set)):
        return [x for x in value if isinstance(x, str) and x.strip()]
    return []


def _score(hit: Mapping[str, Any], record: Mapping[str, Any], query: str) -> tuple[int, str]:
    text = str(hit.get("excerpt") or "")
    name = str(record.get("name") or "").strip()
    name_tokens = [t for t in _words(name) if len(t) >= 4 and t not in _STOP_NAME]
    query_pos = _phrase_position(text, query)
    name_pos = _phrase_position(text, name)
    # Prefer co-mentioned context. A mention is never evidence of identity.
    primary = name_tokens[0] if name_tokens else ""
    primary_pos = _phrase_position(text, primary) if primary else -1
    anchor_pos = name_pos if name_pos >= 0 else primary_pos
    if anchor_pos >= 0:
        vicinity = text[max(0, anchor_pos - 180):anchor_pos + 230]
    elif query_pos >= 0:
        vicinity = text[max(0, query_pos - 180):query_pos + 230]
    else:
        vicinity = text[:410]

    score = 0
    signals: list[str] = []
    if name_pos >= 0 and len(_words(name)) > 1:
        score += 5
        signals.append("full record name")
    elif primary_pos >= 0:
        score += 2
        signals.append("distinctive name term")
        other = [w for w in name_tokens[1:] if _phrase_position(vicinity, w) >= 0]
        if other:
            score += 2
            signals.append("additional name context")

    if anchor_pos >= 0:
        for operator in _values(record, "operator"):
            if _phrase_position(vicinity, operator) >= 0:
                score += 4
                signals.append("reported operator mentioned nearby")
                break
        for district in _values(record, "district") + _values(record, "province"):
            if len(district) >= 4 and _phrase_position(vicinity, district) >= 0:
                score += 1
                signals.append("reported area mentioned nearby")
                break
        for commodity in _values(record, "commodities"):
            if _phrase_position(vicinity, commodity) >= 0:
                score += 1
                signals.append("reported commodity mentioned nearby")
                break

    if not signals:
        signals.append("search phrase only; identity not established")
    return score, "; ".join(signals)


def _normalized(text: str) -> str:
    return " ".join(_words(text))


def _near_duplicate(first: str, second: str, *, same_source: bool) -> bool:
    a, b = _normalized(first), _normalized(second)
    if not a or not b:
        return False
    if a == b:
        return True
    if len(a) < 80 or len(b) < 80:
        return False
    length_ratio = min(len(a), len(b)) / max(len(a), len(b))
    if length_ratio < (0.70 if same_source else 0.92):
        return False
    similarity = SequenceMatcher(None, a, b, autojunk=False).ratio()
    return similarity >= (0.83 if same_source else 0.97)


def rank_candidate_passages(
    candidates: Sequence[Mapping[str, Any]],
    record: Mapping[str, Any],
    *,
    query: str = "",
) -> list[dict[str, Any]]:
    """Provide review ordering and repeat *flags*, without removing evidence.

    Similar snippets within a single source are flagged for optional hiding.
    Cross-source copies are flagged but retained as separate provenance records.
    Results remain unverified; candidates' original status and source keys stay intact.
    """
    term = str(query or "").strip()
    prepared: list[dict[str, Any]] = []
    for index, candidate in enumerate(candidates):
        item = dict(candidate)
        score, note = _score(item, record, term or str(item.get("matched_term") or ""))
        item["review_score"] = score
        item["context_signals"] = note
        item["identity_review"] = "Unverified: confirm exact project/facility identity manually"
        item["duplicate_status"] = "Not flagged"
        item["similar_to"] = ""
        item["_original_position"] = index
        prepared.append(item)

    prepared.sort(key=lambda h: (-h["review_score"], h["_original_position"]))
    # Mark repeats against the best-ranked earlier candidate.
    for i, item in enumerate(prepared):
        for earlier in prepared[:i]:
            same_source = item.get("file") == earlier.get("file")
            if _near_duplicate(str(item.get("excerpt", "")), str(earlier.get("excerpt", "")), same_source=same_source):
                item["duplicate_status"] = "Likely repeat in same source" if same_source else "Possible repeated text across sources"
                item["similar_to"] = f"{earlier.get('file', '')} row {earlier.get('source_row', '')}"
                break
    # One candidate per document per pass: protects source diversity at top-N.
    groups: dict[str, list[dict[str, Any]]] = {}
    for item in prepared:
        groups.setdefault(str(item.get("file", "")), []).append(item)
    ordered: list[dict[str, Any]] = []
    while groups:
        keys = sorted(groups, key=lambda k: (-groups[k][0]["review_score"], groups[k][0]["_original_position"]))
        for key in keys:
            ordered.append(groups[key].pop(0))
            if not groups[key]:
                del groups[key]
    for item in ordered:
        del item["_original_position"]
    return ordered


def display_candidates(
    ranked: Sequence[Mapping[str, Any]],
    *,
    limit: int,
    hide_same_source_repeats: bool = True,
) -> list[dict[str, Any]]:
    """Filter flagged *same-source* repeats while retaining cross-source items."""
    if limit < 1:
        raise ValueError("Display limit must be positive")
    output = []
    for item in ranked:
        if hide_same_source_repeats and item.get("duplicate_status") == "Likely repeat in same source":
            continue
        output.append(dict(item))
        if len(output) >= limit:
            break
    return output


def ranked_candidate_passages_csv(matches: Sequence[Mapping[str, Any]]) -> str:
    fields = ["document", "file", "page", "matched_term", "excerpt", "source_row",
              "review_score", "context_signals", "duplicate_status", "similar_to",
              "identity_review", "evidence_status"]
    buffer = StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    for hit in matches:
        writer.writerow(hit)
    return buffer.getvalue()
