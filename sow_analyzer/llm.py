"""Ollama chat client and batched SOW compliance analysis."""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import requests

from sow_analyzer.config import DEFAULT_MODEL, LAST_RESPONSE_LOG, LLM_BATCH_SIZE, OLLAMA_BASE_URL

logger = logging.getLogger(__name__)

OLLAMA_RETRY_ATTEMPTS = 3
BATCH_SIZE = LLM_BATCH_SIZE
SECTION_SNIPPET_MAX = 2000
FALLBACK_SOW_MAX_CHARS = 24_000


def _call_ollama_chat(
    model: str,
    system: str,
    user: str,
    temperature: float = 0.0,
    max_retries: int = OLLAMA_RETRY_ATTEMPTS,
    base_url: str = OLLAMA_BASE_URL,
) -> str:
    url = f"{base_url}/api/chat"
    prompt_size = len(system) + len(user)
    dynamic_timeout = max(600, min(3600, int(prompt_size * 0.15 + 600)))

    for attempt in range(max_retries):
        try:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": temperature,
                "stream": False,
                "num_predict": 4096,
            }
            resp = requests.post(url, json=payload, timeout=dynamic_timeout)
            resp.raise_for_status()
            content = resp.json().get("message", {}).get("content", "")
            if content:
                return content
            if attempt < max_retries - 1:
                time.sleep(2**attempt)
                continue
            raise ValueError("Model returned empty content after all retries")
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            logger.warning("Ollama request failed (attempt %s/%s): %s", attempt + 1, max_retries, exc)
            if attempt < max_retries - 1:
                time.sleep(2**attempt)
            else:
                raise
        except Exception as exc:
            logger.warning("Ollama API error (attempt %s/%s): %s", attempt + 1, max_retries, exc)
            if attempt < max_retries - 1:
                time.sleep(2**attempt)
            else:
                raise

    raise RuntimeError("Unreachable")


def _build_sow_context(batch: list[dict[str, Any]], sow_text: str) -> str:
    """Prefer matched section excerpts; fall back to a trimmed full document."""
    blocks: list[str] = []
    seen: set[str] = set()
    for item in batch:
        title = item.get("sow_section_title") or item.get("header") or "Section"
        content = (item.get("sow_section_content") or "").strip()
        if not content:
            continue
        key = f"{title}:{content[:80]}"
        if key in seen:
            continue
        seen.add(key)
        blocks.append(f"### {title}\n{content[:SECTION_SNIPPET_MAX]}")

    if blocks:
        return "\n\n".join(blocks)

    return sow_text[:FALLBACK_SOW_MAX_CHARS]


def call_model_json_strict(
    checklist_summary: list[dict[str, Any]],
    sow_text: str,
    model: str | None = None,
) -> dict[str, Any]:
    if not sow_text or len(sow_text.strip()) < 100:
        raise ValueError("SOW text is empty or too short")
    if not checklist_summary:
        raise ValueError("Checklist is empty")

    model = model or DEFAULT_MODEL
    logger.info("Analyzing %s checklist items in batches of %s", len(checklist_summary), BATCH_SIZE)

    all_results: list[dict[str, Any]] = []
    total_batches = (len(checklist_summary) + BATCH_SIZE - 1) // BATCH_SIZE

    for i in range(0, len(checklist_summary), BATCH_SIZE):
        batch = checklist_summary[i : i + BATCH_SIZE]
        batch_num = (i // BATCH_SIZE) + 1
        logger.info("Batch %s/%s (items %s-%s)", batch_num, total_batches, batch[0]["id"], batch[-1]["id"])

        try:
            result = _analyze_batch(batch, sow_text, model)
            all_results.extend(result.get("items", []))
        except Exception as exc:
            logger.error("Batch %s failed: %s", batch_num, exc)
            for item in batch:
                all_results.append(
                    {
                        "id": item["id"],
                        "status": "missing",
                        "evidence_snippet": "",
                        "comment": f"Batch failed: {str(exc)[:80]}",
                    }
                )

    try:
        with open(LAST_RESPONSE_LOG, "w", encoding="utf-8") as f:
            json.dump({"items": all_results}, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        logger.error("Could not write debug log: %s", exc)

    return {"items": all_results}


def _analyze_batch(
    batch: list[dict[str, Any]],
    sow_text: str,
    model: str,
) -> dict[str, Any]:
    system_prompt = (
        "You are a precise SOW compliance analyst. "
        "Return ONLY valid JSON. No preamble. "
        '{"items":[{"id":1,"status":"present","evidence_snippet":"","comment":""}]}'
    )

    prompt_lines: list[str] = []
    expected_ids: set[int] = set()
    for idx, item in enumerate(batch, 1):
        item_id = item["id"]
        expected_ids.add(item_id)
        header = item.get("header", "")
        sub_header = item.get("sub_header", "")
        section = item.get("s_no", "")
        prompt_lines.append(
            f"{idx}. [ID={item_id}] {sub_header} (Look in: {header} / Section {section})"
        )

    sow_context = _build_sow_context(batch, sow_text)
    user_prompt = (
        f"COMPLIANCE CHECK: Analyze ONLY these {len(batch)} items:\n\n"
        + "\n".join(prompt_lines)
        + "\n\nSOW EXCERPTS:\n"
        + sow_context
        + "\n\nRULES:\n"
        "- status must be 'present' or 'missing'\n"
        "- PRESENT: explicit or clearly detailed coverage\n"
        "- MISSING: no mention or only vague reference\n"
        "- evidence_snippet: short exact quote from SOW, or empty if missing\n"
        f"- Return JSON with exactly {len(batch)} items keyed by id\n"
    )

    raw = _call_ollama_chat(model, system_prompt, user_prompt).strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    json_start = clean.find("{")
    json_end = clean.rfind("}")
    if json_start == -1 or json_end == -1:
        raise ValueError("No JSON object in model response")

    parsed = json.loads(clean[json_start : json_end + 1])
    items = parsed.get("items", [])

    filtered: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    for item in items:
        item_id = item.get("id")
        if isinstance(item_id, str) and item_id.isdigit():
            item_id = int(item_id)
        if item_id not in expected_ids or item_id in seen_ids:
            continue
        seen_ids.add(item_id)

        status = str(item.get("status", "")).lower().strip()
        if status not in ("present", "missing"):
            status = "missing"

        evidence = (item.get("evidence", "") or item.get("evidence_snippet", ""))[:150]
        if status == "missing":
            evidence = ""

        filtered.append(
            {
                "id": item_id,
                "status": status,
                "evidence_snippet": evidence,
                "comment": (item.get("comment", "") or "")[:200],
            }
        )

    missing_ids = expected_ids - seen_ids
    for missing_id in missing_ids:
        filtered.append(
            {
                "id": missing_id,
                "status": "missing",
                "evidence_snippet": "",
                "comment": "Not returned by model",
            }
        )

    return {"items": filtered}