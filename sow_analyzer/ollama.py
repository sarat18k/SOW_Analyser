"""Ollama connectivity helpers."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import requests

from sow_analyzer.config import DEFAULT_MODEL, OLLAMA_BASE_URL

logger = logging.getLogger(__name__)


@dataclass
class OllamaStatus:
    reachable: bool
    models: list[str]
    error: str | None = None

    @property
    def model_available(self) -> bool:
        if not self.models:
            return False
        target = DEFAULT_MODEL.split(":")[0]
        return any(m == DEFAULT_MODEL or m.startswith(f"{target}:") for m in self.models)


def fetch_ollama_status(base_url: str = OLLAMA_BASE_URL, timeout: float = 5) -> OllamaStatus:
    try:
        resp = requests.get(f"{base_url}/api/tags", timeout=timeout)
        resp.raise_for_status()
        models = [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
        return OllamaStatus(reachable=True, models=models)
    except Exception as exc:
        logger.warning("Ollama health check failed: %s", exc)
        return OllamaStatus(reachable=False, models=[], error=str(exc))