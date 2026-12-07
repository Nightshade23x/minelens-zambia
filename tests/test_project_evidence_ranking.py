"""Standalone review-only ranking tests; no installer or local mining data required."""
from app.project_evidence_ranking import (
    display_candidates, rank_candidate_passages, ranked_candidate_passages_csv,
)

RECORD = {
    "id": "PROJECT:Mingomba", "name": "Mingomba", "kind": "Verified project evidence",
    "operator": ["KoBold Metals"], "commodities": ["Copper"],
    "province": "", "district": "",
}


def hit(text, file="compact.chunks.jsonl", row=1):
    return {
        "document": file, "file": file, "page": "8", "matched_term": "Mingomba",
        "excerpt": text, "source_row": row,
        "evidence_status": "Candidate mention only (not verified as this project)",
    }


def test_context_score_helps_rank_specific_passage():
    vague = hit("...Mingomba ...", row=2)
    detailed = hit("KoBold Metals described the Mingomba copper project and its exploration plans.", row=1)
    ranked = rank_candidate_passages([vague, detailed], RECORD, query="Mingomba")
    assert ranked[0]["source_row"] == 1
    assert ranked[0]["review_score"] > ranked[1]["review_score"]
    assert "operator" in ranked[0]["context_signals"]


def test_broad_term_does_not_forge_identity():
    generic = hit("Copper demand is expected to rise in the region.")
    ranked = rank_candidate_passages([generic], RECORD, query="Copper")
    assert ranked[0]["review_score"] == 0
    assert "Unverified" in ranked[0]["identity_review"]
    assert ranked[0]["evidence_status"] == generic["evidence_status"]


def test_source_fields_unchanged_and_input_not_mutated():
    original = hit("The Mingomba mine is discussed here.", row=12)
    got = rank_candidate_passages([original], RECORD, query="Mingomba")[0]
    for key, val in original.items():
        assert got[key] == val
    assert "review_score" not in original
    assert "verified" not in got["evidence_status"].split()[0].lower()


def test_flags_same_source_near_duplicates_and_can_hide():
    text = "Mingomba is a named copper prospect with documented plans and surrounding geological exploration information. " * 2
    near_copy = text.replace("documented", "publicized")
    ranked = rank_candidate_passages([hit(text, row=4), hit(near_copy, row=5)], RECORD)
    assert sum(r["duplicate_status"] == "Likely repeat in same source" for r in ranked) == 1
    assert len(display_candidates(ranked, limit=10)) == 1
    assert len(display_candidates(ranked, limit=10, hide_same_source_repeats=False)) == 2


def test_different_sources_preserved_even_identical_text():
    text = "The Mingomba report discusses Copper in the context of KoBold Metals and exploration. " * 3
    ranked = rank_candidate_passages([hit(text, row=1), hit(text, file="yearbook.chunks.jsonl", row=12)], RECORD)
    assert len(display_candidates(ranked, limit=10)) == 2
    assert any("across sources" in r["duplicate_status"] for r in ranked)


def test_source_diversity_within_top_two():
    hits = [hit("KoBold Metals Mingomba Copper", row=i) for i in range(4)]
    hits.append(hit("A separate document discusses Mingomba.", file="yearbook.chunks.jsonl", row=1))
    ranked = rank_candidate_passages(hits, RECORD, query="Mingomba")
    assert {r["file"] for r in ranked[:2]} == {"compact.chunks.jsonl", "yearbook.chunks.jsonl"}


def test_distinctive_facility_name_terms_avoid_forced_match():
    record = {"name": "Baluba Center (Underground) Mine", "operator": ["CNMC Luanshya Copper Mines plc"], "commodities": ["Copper"]}
    broad = hit("Baluba East mine reported activities", row=1)
    close = hit("Baluba Center mine operations were reported in Luanshya.", row=2)
    ranked = rank_candidate_passages([broad, close], record, query="Baluba")
    assert ranked[0]["source_row"] == 2
    assert "Unverified" in ranked[0]["identity_review"]


def test_no_false_duplicate_for_distinct_figures():
    a = hit("Mingomba project has expected capital expenditure of $2 billion, announced in 2026.", row=1)
    b = hit("Mingomba copper output has production potential 300,000 tonnes per year, not measured output.", row=2)
    ranked = rank_candidate_passages([a, b], RECORD)
    assert all(r["duplicate_status"] == "Not flagged" for r in ranked)


def test_csv_includes_signals_and_provenance():
    ranked = rank_candidate_passages([hit("KoBold Metals Mingomba Copper", row=4)], RECORD)
    text = ranked_candidate_passages_csv(ranked)
    assert "context_signals" in text
    assert "compact.chunks.jsonl" in text
    assert "Candidate mention" in text


def test_invalid_display_limit():
    import pytest
    with pytest.raises(ValueError):
        display_candidates([], limit=0)


def test_ranked_candidates_still_work_with_unverified_pdf_picker():
    from app.project_candidate_appendix import prepare_candidate_leads
    ranked = rank_candidate_passages([hit("KoBold Metals and Mingomba Copper exploration", row=15)], RECORD)
    selected = prepare_candidate_leads(ranked)
    assert len(selected) == 1
    assert selected[0]["evidence_status"].startswith("Candidate mention only")
    assert "review_score" not in selected[0]  # Report does not promote ranking metadata to facts.
