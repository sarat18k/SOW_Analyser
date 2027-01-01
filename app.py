"""Streamlit entrypoint for the SOW Analyzer application."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sow_analyzer.checklist import load_edited_checklist
from sow_analyzer.config import DEFAULT_MODEL, OLLAMA_BASE_URL
from sow_analyzer.ollama import fetch_ollama_status
from ui.pages.analysis import page_analysis_and_results
from ui.pages.complete import page_complete_and_download
from ui.pages.upload import page_upload_and_checklist
from ui.state import ensure_state
from ui.styles import inject_styles

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

st.set_page_config(page_title="SOW Analyzer", layout="wide", page_icon="📄")
inject_styles()


def _check_ollama() -> None:
    status = fetch_ollama_status()
    if not status.reachable:
        st.error(
            f"Cannot reach Ollama at `{OLLAMA_BASE_URL}`. "
            f"Start Ollama or set `OLLAMA_BASE_URL` in `.env`. ({status.error})"
        )
        st.stop()
    if not status.model_available:
        st.sidebar.warning(
            f"Model `{DEFAULT_MODEL}` was not found locally. "
            f"Run `ollama pull {DEFAULT_MODEL.split(':')[0]}` or update `DEFAULT_MODEL`."
        )


def main() -> None:
    ensure_state()
    _check_ollama()

    if not st.session_state["checklist_items"]:
        persisted = load_edited_checklist()
        if persisted:
            st.session_state["checklist_items"] = persisted

    st.title("SOW Analyzer")
    st.caption(f"Local LLM via Ollama · model `{DEFAULT_MODEL}`")

    st.sidebar.title("Navigation")
    if st.session_state.get("analysis_in_progress"):
        st.sidebar.warning("Analysis in progress — stay on this page.")

    page = st.sidebar.radio(
        "Go to",
        (
            "Upload & checklist",
            "Analysis & results",
            "Complete & download",
        ),
    )

    st.sidebar.markdown("---")
    if st.session_state["checklist_items"]:
        st.sidebar.success(f"Checklist: {len(st.session_state['checklist_items'])} items")
    else:
        st.sidebar.info("No checklist loaded")

    if st.session_state["result_df"] is not None:
        st.sidebar.success("Analysis available")
    else:
        st.sidebar.info("Analysis not run yet")

    if page == "Upload & checklist":
        page_upload_and_checklist()
    elif page == "Analysis & results":
        page_analysis_and_results()
    else:
        page_complete_and_download()


if __name__ == "__main__":
    main()