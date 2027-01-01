"""Lightweight tool/agent registry for coordinating document and LLM operations."""

from __future__ import annotations

from typing import Any, Callable


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Callable[..., Any]] = {}

    def register(self, name: str, func: Callable[..., Any]) -> Callable[..., Any]:
        self._tools[name] = func
        return func

    def get(self, name: str) -> Callable[..., Any]:
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' is not registered.")
        return self._tools[name]


class Orchestrator:
    def __init__(self) -> None:
        self.tools = ToolRegistry()

    def register_tool(self, name: str, func: Callable[..., Any]) -> Callable[..., Any]:
        return self.tools.register(name, func)