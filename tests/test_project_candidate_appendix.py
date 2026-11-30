"""Regression tests: only explicit unverified candidate mentions enter PDF appendix."""
from datetime import date

import pytest

from app.project_candidate_appendix import (
    CANDIDATE_STATUS, prepare_candidate_leads, selected_candidates_for_record,
)
from app.project_intelligence_report import generate_intelligence_profile_pdf


def lead(n=1):
    return {
        "document": "Zambia Yearbook", "file": "yearbook.chunks.jsonl",
        "page": "4", "matched_term": "Baluba",
        "excerpt": f"Research lead {n}: Baluba & copper <not verified>",
        "source_row": n, "evidence_status": CANDIDATE_STATUS,
    }


def facility():
    return {
        "id": "USGS:ZMB0015:0", "kind": "USGS facility",
        "name": "Baluba Center Mine", "operator": ["Operator"],
        "commodities": ["Copper"], "owners": [], "feature_types": [],
        "status": ["Inactive"], "province": "Copperbelt", "district": "Luanshya",
        "location_description": "Luanshya", "publication_year": 2024,
        "capacity_records": [], "claims": [], "map_lat": None, "map_lon": None,
        "source_title": "USGS Zambia Yearbook", "source_url": "https://doi.org/10.5066/P1KEQASH",
        "source_scope": "Historical snapshot, not current operation", "supporting_urls": [],
    }


def test_empty_and_normalized_candidates():
    assert prepare_candidate_leads(None) == []
    assert prepare_candidate_leads([]) == []
    assert prepare_candidate_leads([lead()])[0]["evidence_status"] == CANDIDATE_STATUS


def test_record_id_isolation():
    bundle = {"record_id": "USGS:ZMB0015:0", "leads": [lead()]}
    assert selected_candidates_for_record(bundle, "PROJECT:Mingomba") == []
    assert len(selected_candidates_for_record(bundle, "USGS:ZMB0015:0")) == 1


def test_candidate_cannot_claim_verification():
    candidate = lead()
    candidate["evidence_status"] = "Verified project claim"
    with pytest.raises(ValueError, match="status"):
        prepare_candidate_leads([candidate])


def test_missing_provenance_refused():
    candidate = lead()
    candidate["source_row"] = None
    with pytest.raises(ValueError, match="row"):
        prepare_candidate_leads([candidate])


def test_duplicate_chunk_refused():
    with pytest.raises(ValueError, match="Duplicate"):
        prepare_candidate_leads([lead(), lead()])


def test_more_than_five_refused():
    with pytest.raises(ValueError, match="at most"):
        prepare_candidate_leads([lead(i) for i in range(1, 7)])


def test_long_excerpt_refused():
    candidate = lead()
    candidate["excerpt"] = "x" * 701
    with pytest.raises(ValueError, match="excerpt"):
        prepare_candidate_leads([candidate])


def test_arbitrary_file_path_refused():
    candidate = lead()
    candidate["file"] = "../../elsewhere.chunks.jsonl"
    with pytest.raises(ValueError, match="filename"):
        prepare_candidate_leads([candidate])


def test_pdf_with_candidates_adds_separate_unverified_appendix():
    fitz = pytest.importorskip("fitz")
    pdf = generate_intelligence_profile_pdf(
        facility(), candidate_passages=[lead()], generated_on=date(2026, 11, 30),
    )
    text = "\n".join(page.get_text() for page in fitz.open(stream=pdf, filetype="pdf"))
    assert "UNVERIFIED research leads" in text
    assert "NOT verified" in text
    assert "Research lead 1" in text
    assert "yearbook.chunks.jsonl" in text
    assert "JSONL row 1" in text
    assert "USGS-reported annual capacities" in text


def test_pdf_without_candidates_leaves_appendix_out():
    fitz = pytest.importorskip("fitz")
    pdf = generate_intelligence_profile_pdf(facility(), generated_on=date(2026, 11, 30))
    text = "\n".join(p.get_text() for p in fitz.open(stream=pdf, filetype="pdf"))
    assert "UNVERIFIED research leads" not in text


def test_pdf_rejects_unverified_lead_format():
    candidate = lead()
    candidate["evidence_status"] = "verified"
    with pytest.raises(ValueError, match="status"):
        generate_intelligence_profile_pdf(facility(), candidate_passages=[candidate])
