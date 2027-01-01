import logging

import streamlit as st

from sow_analyzer.checklist import save_edited_checklist
from ui.helpers import bytes_from_upload, find_insert_position, parse_excel_and_load
from ui.state import clear_app_cache

logger = logging.getLogger(__name__)


def render_checklist_editor() -> None:
    active = st.session_state["checklist_items"]
    deleted = st.session_state["deleted_items"]
    delete_id = None
    restore_id = None

    left, right = st.columns([0.7, 0.3])

    with left:
        st.markdown("<div class='checklist-box'>", unsafe_allow_html=True)
        if not active:
            st.markdown(
                "<div class='muted'>No checklist items. Upload an Excel checklist to begin.</div>",
                unsafe_allow_html=True,
            )
        else:
            for idx, item in enumerate(active):
                c0, c1 = st.columns([0.93, 0.07])
                with c0:
                    st.markdown(
                        f"<div class='compact'><strong>{item.get('header', 'N/A')}</strong> — "
                        f"{item.get('sub_header', 'N/A')} "
                        f"<span class='muted'>({item.get('category', 'N/A')})</span></div>",
                        unsafe_allow_html=True,
                    )
                with c1:
                    if st.button("Remove", key=f"del_{item['id']}"):
                        delete_id = item["id"]
                        item["_orig_index"] = idx
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='deleted-box'>", unsafe_allow_html=True)
        st.markdown("**Deleted items**")
        if not deleted:
            st.markdown("<div class='muted'>None</div>", unsafe_allow_html=True)
        else:
            for item in deleted:
                c0, c1 = st.columns([0.7, 0.3])
                with c0:
                    st.markdown(
                        f"<div class='compact' style='font-size:12px'>"
                        f"{item.get('header', '')} — {item.get('sub_header', '')}</div>",
                        unsafe_allow_html=True,
                    )
                with c1:
                    if st.button("Restore", key=f"restore_{item['id']}"):
                        restore_id = item["id"]
        st.markdown("</div>", unsafe_allow_html=True)

    if delete_id is not None:
        item = next(i for i in active if i["id"] == delete_id)
        st.session_state["checklist_items"] = [i for i in active if i["id"] != delete_id]
        st.session_state["deleted_items"].append(item)
        save_edited_checklist(st.session_state["checklist_items"])
        st.rerun()

    if restore_id is not None:
        item = next(i for i in deleted if i["id"] == restore_id)
        orig_idx = item.pop("_orig_index", len(active))
        active.insert(min(orig_idx, len(active)), item)
        st.session_state["deleted_items"] = [i for i in deleted if i["id"] != restore_id]
        save_edited_checklist(st.session_state["checklist_items"])
        st.rerun()


def render_add_checklist_form() -> None:
    st.markdown("---")
    if st.button("Add checklist item"):
        st.session_state["show_add_form"] = not st.session_state.get("show_add_form", False)

    if not st.session_state.get("show_add_form", False):
        return

    with st.form("add_item_form", clear_on_submit=True):
        h = st.text_input("Header", placeholder="Project Scope")
        s = st.text_input("Sub header", placeholder="Define deliverables")
        c = st.selectbox("Category", ["Mandatory", "Good to have", "Optional"])
        col1, col2 = st.columns(2)
        submitted = col1.form_submit_button("Add", use_container_width=True)
        cancelled = col2.form_submit_button("Cancel", use_container_width=True)
        if submitted and s.strip():
            all_ids = [i["id"] for i in st.session_state["checklist_items"]] + [
                i["id"] for i in st.session_state["deleted_items"]
            ]
            new_id = max(all_ids, default=0) + 1
            new_item = {"id": new_id, "header": h.strip(), "sub_header": s.strip(), "category": c}
            pos = find_insert_position(st.session_state["checklist_items"], h.strip())
            st.session_state["checklist_items"].insert(pos, new_item)
            save_edited_checklist(st.session_state["checklist_items"])
            st.session_state["show_add_form"] = False
            st.rerun()
        if cancelled:
            st.session_state["show_add_form"] = False
            st.rerun()


def page_upload_and_checklist() -> None:
    st.markdown("## Upload documents")
    c1, c2 = st.columns(2)
    with c1:
        excel = st.file_uploader("Checklist Excel (.xlsx)", type=["xlsx"], key="excel_upload")
    with c2:
        sow_doc = st.file_uploader("SOW (.pdf or .docx)", type=["pdf", "docx"], key="sow_upload")

    if sow_doc is not None:
        try:
            st.session_state["uploaded_sow_bytes"] = bytes_from_upload(sow_doc)
            st.session_state["uploaded_sow_name"] = sow_doc.name
        except ValueError as exc:
            st.error(str(exc))
            st.session_state["uploaded_sow_bytes"] = None
            st.session_state["uploaded_sow_name"] = None
    if st.session_state.get("uploaded_sow_bytes"):
        st.success(f"SOW ready: {st.session_state.get('uploaded_sow_name')}")

    st.markdown("---")
    b1, b2 = st.columns(2)
    with b1:
        if st.button("Load Excel", use_container_width=True):
            if excel:
                with st.spinner("Parsing checklist..."):
                    parse_excel_and_load(bytes_from_upload(excel))
                    st.rerun()
            else:
                st.warning("Upload an Excel file first.")
    with b2:
        if st.button("Clear session", use_container_width=True):
            clear_app_cache()
            st.rerun()

    st.markdown("---")
    with st.expander("Checklist editor", expanded=True):
        render_checklist_editor()
    render_add_checklist_form()