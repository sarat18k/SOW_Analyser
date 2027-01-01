import io
import logging

import streamlit as st

try:
    from streamlit_aggrid import AgGrid, GridOptionsBuilder
except ImportError:
    from st_aggrid import AgGrid, GridOptionsBuilder

from sow_analyzer.agents import AgentManager
from sow_analyzer.config import DEFAULT_MODEL
from sow_analyzer.results import compliance_metrics
from ui.debug import render_last_model_response
from ui.helpers import (
    GRID_HEIGHT,
    apply_filters,
    build_status_filter_options,
    get_file_extension,
)

logger = logging.getLogger(__name__)


def page_analysis_and_results() -> None:
    if not st.session_state["checklist_items"]:
        st.warning("Load a checklist on the Upload page first.")
        return

    st.markdown("## Analysis & results")
    if st.session_state.get("uploaded_sow_name"):
        st.caption(f"Document: {st.session_state['uploaded_sow_name']}")

    if st.button("Run analysis", type="primary", use_container_width=True):
        if not st.session_state.get("uploaded_sow_bytes"):
            st.error("Upload a SOW on the Upload page.")
        else:
            st.session_state["analysis_in_progress"] = True
            with st.spinner("Analyzing document (this may take several minutes)..."):
                try:
                    file_type = get_file_extension(st.session_state["uploaded_sow_name"])
                    manager = AgentManager(model=DEFAULT_MODEL)
                    res, summ, sow, human = manager.analyze(
                        None,
                        st.session_state["uploaded_sow_bytes"],
                        file_type,
                        st.session_state["checklist_items"],
                    )
                    st.session_state.update(
                        {
                            "result_df": res,
                            "summary_df": summ,
                            "sow_text": sow,
                            "human_summary": human,
                            "missing_answers": {},
                            "preview_generated": False,
                            "analysis_in_progress": False,
                        }
                    )
                    st.success("Analysis complete.")
                except Exception as exc:
                    st.session_state["analysis_in_progress"] = False
                    st.error(f"Analysis failed: {exc}")
                    logger.exception("Analysis error")

    if st.session_state["result_df"] is None:
        st.info("Run analysis to see compliance results.")
        return

    if st.session_state.get("human_summary"):
        st.info(st.session_state["human_summary"])

    df = st.session_state["result_df"]
    metrics = compliance_metrics(df)
    m1, m2, m3 = st.columns(3)
    m1.metric("Total requirements", metrics["total"])
    m2.metric("Present", metrics["present"])
    m3.metric("Missing", metrics["missing"])

    summary_df = st.session_state.get("summary_df")
    if summary_df is not None and not summary_df.empty:
        with st.expander("Summary by category", expanded=False):
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
    if df.empty:
        st.warning("No results returned.")
        return

    for col in ("category", "status", "sub_header"):
        if col not in df.columns:
            st.error(f"Missing column in results: {col}")
            return

    categories = ["All"] + sorted(c for c in df["category"].dropna().unique() if c)
    statuses = build_status_filter_options(df)
    st.session_state.setdefault("filter_category", "All")
    st.session_state.setdefault("filter_status", "All")

    c1, c2 = st.columns(2)
    with c1:
        st.session_state.filter_category = st.selectbox(
            "Category",
            categories,
            index=categories.index(st.session_state.filter_category)
            if st.session_state.filter_category in categories
            else 0,
        )
    with c2:
        st.session_state.filter_status = st.selectbox(
            "Status",
            statuses,
            index=statuses.index(st.session_state.filter_status)
            if st.session_state.filter_status in statuses
            else 0,
        )

    filtered = apply_filters(
        df, st.session_state.filter_category, st.session_state.filter_status, "All"
    )
    gb = GridOptionsBuilder.from_dataframe(filtered)
    gb.configure_default_column(resizable=True, filterable=True, wrapText=True, autoHeight=True)
    for col, width in (
        ("category", 120),
        ("status", 100),
        ("header", 180),
        ("sub_header", 240),
        ("evidence_snippet", 280),
        ("comment", 200),
    ):
        if col in filtered.columns:
            gb.configure_column(col, width=width)
    AgGrid(filtered, gridOptions=gb.build(), height=GRID_HEIGHT, theme="streamlit")

    csv_buffer = io.StringIO()
    filtered.to_csv(csv_buffer, index=False)
    st.download_button(
        "Download filtered results (CSV)",
        csv_buffer.getvalue(),
        file_name="sow_analysis_results.csv",
        mime="text/csv",
        use_container_width=False,
    )

    render_last_model_response()