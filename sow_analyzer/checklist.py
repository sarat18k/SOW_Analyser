"""Persist user-edited checklist items between sessions."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from sow_analyzer.config import EDITED_CHECKLIST_PATH

logger = logging.getLogger(__name__)


def load_edited_checklist(path: str | None = None) -> list[dict[str, Any]]:
    path = path or EDITED_CHECKLIST_PATH
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not load checklist from %s: %s", path, exc)
        return []


def save_edited_checklist(items: list[dict[str, Any]], path: str | None = None) -> None:
    path = path or EDITED_CHECKLIST_PATH
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    logger.info("Saved %s checklist items to %s", len(items), path)