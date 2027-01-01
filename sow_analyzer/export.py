"""Merge user answers into SOW text and export DOCX."""

from __future__ import annotations

import io
import logging
from datetime import datetime
from typing import Any

from docx import Document

logger = logging.getLogger(__name__)


def merge_answers_into_text(sow_text: str, answers: list[dict[str, Any]]) -> str:
    if not answers:
        return sow_text

    result = sow_text
    insertions: list[tuple[int, str, dict[str, Any]]] = []
    matched_ids: set[Any] = set()

    for ans in answers:
        sub_header = ans.get("sub_header", "").strip()
        answer_text = ans.get("answer", "").strip()
        if not sub_header or not answer_text:
            continue

        pos = result.lower().find(sub_header.lower())
        if pos == -1:
            continue
        line_end = result.find("\n", pos)
        if line_end == -1:
            line_end = len(result)
        insertions.append((line_end, answer_text, ans))
        item_id = ans.get("item_id")
        if item_id is not None:
            matched_ids.add(item_id)

    for pos, answer_text, _ in sorted(insertions, reverse=True):
        block = f"\n\n**[Response]** {answer_text}\n"
        result = result[:pos] + block + result[pos:]

    unmatched = [
        a
        for a in answers
        if a.get("answer", "").strip() and a.get("item_id") not in matched_ids
    ]

    if unmatched:
        result += "\n\n=== ADDITIONAL RESPONSES (Could not match to sections) ===\n"
        for ans in unmatched:
            result += (
                f"\n**{ans.get('header', '')} - {ans.get('sub_header', '')}**\n"
                f"{ans.get('answer', '')}\n"
            )

    logger.info("Merged %s answers into SOW (%s unmatched)", len(insertions), len(unmatched))
    return result


def build_docx_bytes_from_text(
    text: str,
    answers: list[dict[str, Any]] | None = None,
) -> bytes:
    doc = Document()
    title = doc.add_heading("Statement of Work - Completed", 0)
    title.alignment = 1

    meta = doc.add_paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    meta.alignment = 2
    doc.add_paragraph()

    for line in text.split("\n"):
        line = line.strip()
        if not line:
            doc.add_paragraph()
        elif line.startswith("###"):
            doc.add_heading(line.replace("###", "").strip(), level=3)
        elif line.startswith("##"):
            doc.add_heading(line.replace("##", "").strip(), level=2)
        elif line.startswith("#"):
            doc.add_heading(line.replace("#", "").strip(), level=1)
        elif line.startswith("**") and line.endswith("**"):
            para = doc.add_paragraph()
            run = para.add_run(line.replace("**", ""))
            run.bold = True
        else:
            doc.add_paragraph(line)

    if answers:
        doc.add_page_break()
        doc.add_heading("Summary of Responses", level=1)
        for ans in answers:
            para = doc.add_paragraph()
            header = ans.get("header", "N/A")
            sub_header = ans.get("sub_header", "N/A")
            run = para.add_run(f"{header} - {sub_header}: ")
            run.bold = True
            para.add_run(ans.get("answer", ""))

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()