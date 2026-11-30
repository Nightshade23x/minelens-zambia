"""Safely prepare manually selected, UNVERIFIED document mentions for reports.

Not entity resolution and not a new verified-claim pipeline. Does not read files,
call a model, or access the network. The caller must select candidates manually.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

MAX_LEADS = 5
CANDIDATE_STATUS = "Candidate mention only (not verified as this project)"


def prepare_candidate_leads(leads: Sequence[Mapping[str, Any]] | None) -> list[dict[str, Any]]:
    """Validate and retain source pointers from the original lexical search.

    Refuses free-form 'claim' records, missing provenance, duplicate chunk rows,
    and excessive volume. The data remains unverified even after user selection.
    """
    if leads is None:
        return []
    if not isinstance(leads, (list, tuple)) or len(leads) > MAX_LEADS:
        raise ValueError(f"Select at most {MAX_LEADS} candidate mentions")

    required_limits = {
        "document": 220,
        "file": 220,
        "page": 80,
        "matched_term": 90,
        "excerpt": 700,
    }
    selected: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    for lead in leads:
        if not isinstance(lead, Mapping):
            raise ValueError("Candidate mention must be a source-search record")
        if lead.get("evidence_status") != CANDIDATE_STATUS:
            raise ValueError("Candidate mention has unsupported evidence status")
        item: dict[str, Any] = {}
        for field, maximum in required_limits.items():
            value = lead.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > maximum:
                raise ValueError(f"Candidate mention has invalid {field}")
            item[field] = value.strip()
        if not item["file"].endswith(".chunks.jsonl") or "/" in item["file"] or "\\" in item["file"]:
            raise ValueError("Candidate mention file must be a local chunk filename")
        row = lead.get("source_row")
        if type(row) is not int or row < 1:
            raise ValueError("Candidate mention needs a valid JSONL row")
        item["source_row"] = row
        item["evidence_status"] = CANDIDATE_STATUS
        key = (item["file"], row)
        if key in seen:
            raise ValueError("Duplicate document chunk in selected mentions")
        seen.add(key)
        selected.append(item)
    return selected


def selected_candidates_for_record(bundle: Any, record_id: str) -> list[dict[str, Any]]:
    """Prevent a selection from one catalog ID leaking into another report."""
    if not isinstance(bundle, dict) or bundle.get("record_id") != record_id:
        return []
    return prepare_candidate_leads(bundle.get("leads"))
