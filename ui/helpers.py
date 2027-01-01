import io
import logging
from typing import Any

import pandas as pd
import streamlit as st

from sow_analyzer.agents import orch
from sow_analyzer.checklist import save_edited_checklist
from sow_analyzer.config import MAX_UPLOAD_BYTES

logger = logging.getLogger(__name__)

GRID_HEIGHT = 400
PREVIEW_HEIGHT = 400
STATUS_OPTIONS_BASE = ["present", "missing"]


def bytes_from_upload(uploaded) -> bytes:
    uploaded.seek(0)
    data = uploaded.read()
    if len(data) > MAX_UPLOAD_BYTES:
        limit_mb = MAX_UPLOAD_BYTES // (1024 * 1024)
        raise ValueError(f"File exceeds {limit_mb} MB upload limit.")
    return data


def get_file_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def build_status_filter_options(df: pd.DataFrame) -> list[str]:
    status_options = set(df["status"].dropna().unique().tolist())
    status_options.update(STATUS_OPTIONS_BASE)
    return ["All"] + sorted(s for s in status_options if s)


def apply_filters(df: pd.DataFrame, category: str, status: str, sub_header: str) -> pd.DataFrame:
    out = df.copy()
    if category != "All":
        out = out[out["category"] == category]
    if status != "All":
        out = out[out["status"] == status]
    if sub_header != "All":
        out = out[out["sub_header"] == sub_header]
    return out


def build_answers_list(df: pd.DataFrame, missing_answers: dict) -> list[dict[str, Any]]:
    answers: list[dict[str, Any]] = []
    for item_id, answer_text in missing_answers.items():
        if not answer_text.strip():
            continue
        try:
            row = df[df["id"] == item_id].iloc[0]
            answers.append(
                {
                    "item_id": item_id,
                    "header": str(row["header"]).strip(),
                    "sub_header": str(row["sub_header"]).strip(),
                    "answer": answer_text.strip(),
                }
            )
        except IndexError:
            logger.warning("Item %s not found in results", item_id)
    return answers


def find_insert_position(checklist_items: list[dict[str, Any]], header: str) -> int:
    target = header.strip()
    indices = [
        idx for idx, item in enumerate(checklist_items) if item.get("header", "").strip() == target
    ]
    return (indices[-1] + 1) if indices else len(checklist_items)


def parse_excel_and_load(excel_bytes: bytes) -> None:
    try:
        parsed = orch.tools.get("parse_excel")(io.BytesIO(excel_bytes))
        st.session_state["checklist_items"] = parsed
        st.session_state["deleted_items"] = []
        save_edited_checklist(parsed)
        st.success(f"Checklist loaded: {len(parsed)} items")
    except ValueError as exc:
        st.error(str(exc))
    except Exception as exc:
        st.error(f"Failed to parse Excel: {exc}")
        logger.exception("Excel parse error")