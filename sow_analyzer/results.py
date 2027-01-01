"""Normalize merged checklist + model output for UI and export."""

from __future__ import annotations

import pandas as pd

RESULT_COLUMNS = (
    "id",
    "category",
    "header",
    "sub_header",
    "status",
    "evidence_snippet",
    "comment",
)


def _pick_series(df: pd.DataFrame, name: str) -> pd.Series:
    model_col = f"{name}_model"
    if model_col in df.columns:
        return df[model_col]
    if name in df.columns:
        return df[name]
    return pd.Series([""] * len(df), index=df.index)


def finalize_analysis_frame(merged: pd.DataFrame) -> pd.DataFrame:
    """Coalesce model columns and enforce consistent status semantics."""
    out = merged.copy()
    out["status"] = _pick_series(out, "status").fillna("missing").astype(str).str.lower()
    out["evidence_snippet"] = _pick_series(out, "evidence_snippet").fillna("").astype(str)
    out["comment"] = _pick_series(out, "comment").fillna("").astype(str)

    has_evidence = out["evidence_snippet"].str.strip() != ""
    out.loc[has_evidence, "status"] = "present"

    present = [c for c in RESULT_COLUMNS if c in out.columns]
    return out[present].sort_values("id").reset_index(drop=True)


def compliance_metrics(df: pd.DataFrame) -> dict[str, int]:
    if df.empty or "status" not in df.columns:
        return {"total": 0, "present": 0, "missing": 0}
    total = len(df)
    present = int((df["status"] == "present").sum())
    missing = int((df["status"] == "missing").sum())
    return {"total": total, "present": present, "missing": missing}