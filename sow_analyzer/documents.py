"""Extract text from SOW documents and parse compliance checklists from Excel."""

from __future__ import annotations

import io
import logging
from typing import Any

import pandas as pd
from docx import Document
from PyPDF2 import PdfReader

logger = logging.getLogger(__name__)

MAX_PDF_PAGES = 500
MAX_TEXT_LENGTH = 1_000_000
MAX_EXCEL_ROWS = 10_000


def parse_checklist_from_excel(file_like: io.BytesIO) -> list[dict[str, Any]]:
    try:
        df = pd.read_excel(file_like, header=0)
    except Exception as exc:
        logger.error("Failed to read Excel: %s", exc)
        raise ValueError(f"Failed to read Excel file: {exc}") from exc

    if df.empty:
        raise ValueError("Checklist Excel appears empty.")

    if all(str(c).startswith("Unnamed") for c in df.columns):
        file_like.seek(0)
        raw = pd.read_excel(file_like, header=None)
        header_idx = next((i for i, r in raw.iterrows() if not r.isna().all()), None)
        if header_idx is None:
            raise ValueError("Could not locate header row.")
        df = raw.iloc[header_idx + 1 :].copy()
        df.columns = raw.iloc[header_idx]

    df = df.dropna(axis=1, how="all")
    if df.empty:
        raise ValueError("Excel has headers but no data rows.")
    if len(df) > MAX_EXCEL_ROWS:
        raise ValueError(f"Excel file exceeds maximum {MAX_EXCEL_ROWS} rows")

    norm = {c: str(c).lower() for c in df.columns}

    def _find(keys: list[str]) -> str | None:
        for col, name in norm.items():
            if any(k in name for k in keys):
                return col
        return None

    s_no_col = _find(["s.no", "serial", "no"])
    header_col = _find(["header", "section", "module"])
    sub_col = _find(["sub", "requirement", "item", "description"])
    category_col = _find(["category", "priority", "type"])

    if sub_col is None:
        lengths = {c: df[c].astype(str).map(len).sum() for c in df.columns}
        sub_col = max(lengths, key=lengths.get)

    if header_col:
        df[header_col] = df[header_col].ffill()
    if s_no_col:
        df[s_no_col] = df[s_no_col].ffill()

    items: list[dict[str, Any]] = []
    for _, row in df.iterrows():
        if pd.isna(row[sub_col]):
            continue
        items.append(
            {
                "id": len(items) + 1,
                "s_no": str(row[s_no_col]) if s_no_col else None,
                "header": str(row[header_col]) if header_col else "",
                "sub_header": str(row[sub_col]).strip(),
                "category": str(row[category_col]).strip() if category_col else "Mandatory",
            }
        )

    if not items:
        raise ValueError("No checklist items parsed.")

    logger.info("Parsed %s checklist items from Excel", len(items))
    return items


def extract_text_from_pdf(file_like: io.BytesIO) -> str:
    try:
        reader = PdfReader(file_like)
    except Exception as exc:
        raise ValueError(f"Failed to read PDF file: {exc}") from exc

    if len(reader.pages) > MAX_PDF_PAGES:
        raise ValueError(f"PDF exceeds maximum {MAX_PDF_PAGES} pages")

    parts: list[str] = []
    for page_num, page in enumerate(reader.pages):
        try:
            parts.append(page.extract_text() or "")
        except Exception as exc:
            logger.warning("PDF page %s extraction failed: %s", page_num + 1, exc)
            parts.append("")

    text = "\n\n".join(parts)
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"Extracted text exceeds {MAX_TEXT_LENGTH} characters")
    return text


def extract_text_from_docx(file_like: io.BytesIO) -> str:
    try:
        doc = Document(file_like)
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        text = "\n\n".join(parts)
        if len(text) > MAX_TEXT_LENGTH:
            raise ValueError(f"Extracted text exceeds {MAX_TEXT_LENGTH} characters")
        return text
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Failed to read DOCX file: {exc}") from exc


def extract_text_from_document(file_like: io.BytesIO, file_type: str) -> str:
    ext = file_type.lower().lstrip(".")
    if ext == "pdf":
        return extract_text_from_pdf(file_like)
    if ext in ("docx", "doc"):
        return extract_text_from_docx(file_like)
    raise ValueError(f"Unsupported file type: {file_type}. Use PDF or DOCX.")