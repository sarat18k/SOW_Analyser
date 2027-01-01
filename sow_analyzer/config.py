"""Application configuration loaded from environment variables."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

_PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = _PACKAGE_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

load_dotenv(PROJECT_ROOT / ".env")

DATA_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "mistral:latest")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")

EDITED_CHECKLIST_PATH = os.getenv(
    "EDITED_CHECKLIST_PATH",
    str(DATA_DIR / "edited_checklist.json"),
)
LAST_RESPONSE_LOG = os.getenv(
    "LAST_RESPONSE_LOG",
    str(DATA_DIR / "last_model_response.log"),
)

DEBUG_MODE = os.getenv("SOW_DEBUG", "0").strip().lower() in ("1", "true", "yes")

LLM_BATCH_SIZE = max(1, int(os.getenv("LLM_BATCH_SIZE", "8")))
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "25")) * 1024 * 1024