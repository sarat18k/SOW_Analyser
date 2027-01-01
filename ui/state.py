import logging
import os

import streamlit as st

from sow_analyzer.checklist import save_edited_checklist
from sow_analyzer.config import EDITED_CHECKLIST_PATH

logger = logging.getLogger(__name__)

SESSION_DEFAULTS = {
    "checklist_items": [],
    "deleted_items": [],
    "show_add_form": False,
    "result_df": None,
    "summary_df": None,
    "sow_text": None,
    "human_summary": None,
    "merged_text": None,
    "preview_generated": False,
    "missing_answers": {},
    "uploaded_sow_bytes": None,
    "uploaded_sow_name": None,
    "analysis_in_progress": False,
    "analysis_error": None,
}


def ensure_state() -> None:
    for key, value in SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def clear_app_cache() -> None:
    try:
        if os.path.exists(EDITED_CHECKLIST_PATH):
            os.remove(EDITED_CHECKLIST_PATH)
    except OSError as exc:
        logger.warning("Could not remove checklist file: %s", exc)
    for key in list(st.session_state.keys()):
        del st.session_state[key]