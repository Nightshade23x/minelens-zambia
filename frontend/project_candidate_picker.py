"""Manual source-candidate selection for an explicitly UNVERIFIED PDF appendix."""
from __future__ import annotations

import hashlib
import json

import streamlit as st

from app.project_candidate_appendix import MAX_LEADS, prepare_candidate_leads

BUNDLE_KEY = "ml_candidate_report_bundle"


def render_candidate_picker(record_id: str, hits: list[dict], query: str) -> None:
    """Show manual selection controls beneath local document search results."""
    st.markdown("**Review candidate passages for a PDF appendix**")
    st.caption(
        "Choose individual research leads. A selected mention is **not a verified "
        "fact** and will not be added to the project claims table."
    )
    fingerprint = hashlib.sha256(json.dumps(
        [(h.get("file"), h.get("source_row")) for h in hits],
        sort_keys=True, default=str,
    ).encode("utf-8")).hexdigest()[:10]
    ids = list(range(len(hits)))
    choices = st.multiselect(
        f"Candidate passages to include (maximum {MAX_LEADS})",
        options=ids,
        format_func=lambda i: f"{hits[i]['document']} | p. {hits[i]['page']} | row {hits[i]['source_row']}",
        key=f"ml_candidate_picks_{record_id}_{fingerprint}",
        max_selections=MAX_LEADS,
    )
    if st.button(
        "Send selected research leads to PDF generator",
        key=f"ml_candidate_send_{record_id}", disabled=not choices,
    ):
        try:
            selected = prepare_candidate_leads([hits[i] for i in choices])
        except ValueError as exc:
            st.error(f"Cannot use these candidates: {exc}")
            return
        st.session_state[BUNDLE_KEY] = {
            "record_id": record_id,
            "query": query,
            "leads": selected,
        }
        st.session_state["minelens_pending_profile_id"] = record_id
        st.switch_page("pages/Research_Report_Generator.py")
