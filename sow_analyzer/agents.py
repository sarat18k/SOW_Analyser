"""SOW analysis agent and coordinator."""

from __future__ import annotations

import io
import logging
from typing import Any

import pandas as pd

from sow_analyzer import documents, export, llm
from sow_analyzer.config import DEFAULT_MODEL
from sow_analyzer.orchestrator import Orchestrator
from sow_analyzer.results import finalize_analysis_frame
from sow_analyzer.sections import DEFAULT_HEADER_SYNONYMS, extract_sections_from_text, find_best_section

logger = logging.getLogger(__name__)

orch = Orchestrator()
orch.register_tool("parse_excel", documents.parse_checklist_from_excel)
orch.register_tool("extract_pdf_text", documents.extract_text_from_pdf)
orch.register_tool("extract_docx_text", documents.extract_text_from_docx)
orch.register_tool("extract_document_text", documents.extract_text_from_document)
orch.register_tool("call_model_json", llm.call_model_json_strict)
orch.register_tool("merge_answers_text", export.merge_answers_into_text)


class AnalyzerAgent:
    def __init__(self, orchestrator: Orchestrator, model: str = DEFAULT_MODEL) -> None:
        self.orch = orchestrator
        self.model = model

    def run(
        self,
        excel_bytes: bytes | None = None,
        sow_bytes: bytes | None = None,
        sow_file_type: str | None = None,
        checklist_items: list[dict[str, Any]] | None = None,
    ) -> tuple[Any, Any, str, str]:
        if not sow_bytes:
            raise ValueError("SOW document bytes are required")
        if not sow_file_type:
            raise ValueError("SOW file type must be 'pdf' or 'docx'")

        extract_tool = self.orch.tools.get("extract_document_text")
        model_tool = self.orch.tools.get("call_model_json")

        sow_text = extract_tool(io.BytesIO(sow_bytes), sow_file_type)
        sow_sections = extract_sections_from_text(sow_text)

        if checklist_items is None:
            if not excel_bytes:
                raise ValueError("Provide excel_bytes or checklist_items")
            checklist = self.orch.tools.get("parse_excel")(io.BytesIO(excel_bytes))
        else:
            checklist = checklist_items

        checklist_summary: list[dict[str, Any]] = []
        for item in checklist:
            title, content = find_best_section(
                item["header"], sow_sections, DEFAULT_HEADER_SYNONYMS
            )
            enriched = {
                **item,
                "sow_section_title": title,
                "sow_section_content": content or "",
            }
            checklist_summary.append(
                {
                    "id": enriched["id"],
                    "header": enriched["header"],
                    "sub_header": enriched["sub_header"],
                    "category": enriched["category"],
                    "s_no": enriched.get("s_no"),
                    "sow_section_title": title,
                    "sow_section_content": content or "",
                }
            )

        model_out = model_tool(checklist_summary, sow_text, self.model)
        checklist_df = pd.DataFrame(checklist)

        items_list = model_out.get("items", []) if isinstance(model_out, dict) else []
        results_df = pd.DataFrame(items_list) if items_list else pd.DataFrame()

        merged = checklist_df.merge(results_df, on="id", how="left", suffixes=("_checklist", "_model"))
        if results_df.empty or not any(
            c in merged.columns for c in ("status", "status_model")
        ):
            raise KeyError("Model response did not include status")

        merged = finalize_analysis_frame(merged)

        summary = merged.groupby(["category", "status"])["id"].count().reset_index()
        summary_pivot = (
            summary.pivot(index="category", columns="status", values="id")
            .fillna(0)
            .astype(int)
            .reset_index()
        )

        missing = merged[merged["status"] == "missing"]
        human_summary = (
            f"Missing {len(missing)} section(s): "
            + ", ".join(missing["sub_header"].head(5).tolist())
            if not missing.empty
            else "All sections present."
        )

        logger.info("Analysis complete (%s items)", len(merged))
        return merged, summary_pivot, sow_text, human_summary


class AgentManager:
    def __init__(self, model: str = DEFAULT_MODEL) -> None:
        self.model = model
        self.orch = orch

    def analyze(
        self,
        excel_bytes: bytes | None,
        sow_bytes: bytes,
        sow_file_type: str,
        checklist_items: list[dict[str, Any]] | None = None,
    ) -> tuple[Any, Any, str, str]:
        agent = AnalyzerAgent(self.orch, model=self.model)
        return agent.run(
            excel_bytes=excel_bytes,
            sow_bytes=sow_bytes,
            sow_file_type=sow_file_type,
            checklist_items=checklist_items,
        )

    def complete_and_generate(self, sow_text: str, answers: list[dict[str, Any]]) -> str:
        return self.orch.tools.get("merge_answers_text")(sow_text, answers)