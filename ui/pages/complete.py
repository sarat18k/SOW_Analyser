import logging

import streamlit as st

from sow_analyzer.export import build_docx_bytes_from_text, merge_answers_into_text
from ui.helpers import PREVIEW_HEIGHT, build_answers_list

logger = logging.getLogger(__name__)


def page_complete_and_download() -> None:
    if st.session_state["result_df"] is None:
        st.warning("Run analysis on the Analysis page first.")
        return

    st.markdown("## Complete missing sections")
    df = st.session_state["result_df"]
    missing_mandatory = df[(df["status"] == "missing") & (df["category"] == "Mandatory")]

    if missing_mandatory.empty:
        st.success("All mandatory checklist items are present.")
    else:
        st.warning(f"{len(missing_mandatory)} mandatory item(s) need content.")
        with st.form("missing_mandatory_form"):
            temp_answers: dict = {}
            for _, row in missing_mandatory.iterrows():
                st.markdown(f"**{row['header']}** → {row['sub_header']}")
                if row.get("evidence_snippet"):
                    st.caption(f"Evidence: {row['evidence_snippet']}")
                temp_answers[row["id"]] = st.text_area(
                    "Suggested content",
                    value=st.session_state["missing_answers"].get(row["id"], ""),
                    height=120,
                    key=f"answer_{row['id']}",
                )
            if st.form_submit_button("Save answers", type="primary"):
                saved = 0
                for item_id, text in temp_answers.items():
                    if text.strip():
                        st.session_state["missing_answers"][item_id] = text.strip()
                        saved += 1
                if saved:
                    st.session_state["preview_generated"] = False
                    st.rerun()

    answered = sum(1 for v in st.session_state["missing_answers"].values() if v.strip())
    if len(missing_mandatory) > 0:
        st.progress(answered / len(missing_mandatory))
        st.caption(f"{answered}/{len(missing_mandatory)} mandatory sections drafted")

    st.markdown("---")
    st.markdown("### Preview & download")

    if st.button("Generate preview", type="primary"):
        if not st.session_state["missing_answers"]:
            st.warning("Save answers before generating a preview.")
        else:
            answers_list = build_answers_list(df, st.session_state["missing_answers"])
            st.session_state["merged_text"] = merge_answers_into_text(
                st.session_state["sow_text"], answers_list
            )
            st.session_state["preview_generated"] = True

    if st.session_state.get("merged_text"):
        with st.expander("Preview", expanded=True):
            st.text_area(
                "Completed SOW",
                st.session_state["merged_text"],
                height=PREVIEW_HEIGHT,
                disabled=True,
            )

    if st.session_state.get("preview_generated"):
        answers_list = build_answers_list(df, st.session_state["missing_answers"])
        docx_bytes = build_docx_bytes_from_text(
            st.session_state["merged_text"],
            answers=answers_list,
        )
        st.download_button(
            "Download DOCX",
            docx_bytes,
            file_name="sow_complete.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
            use_container_width=True,
        )