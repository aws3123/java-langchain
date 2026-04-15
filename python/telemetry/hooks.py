"""Telemetry hook abstractions for logging LangGraph node activity."""

from __future__ import annotations

from typing import Protocol

from schemas.log import NodeLog


class TelemetryHook(Protocol):
    """Contract for recording node execution details."""

    def record_node(self, log: NodeLog) -> None:
        ...

    def record_error(self, log: NodeLog, exc: Exception) -> None:
        ...


class NoOpTelemetry(TelemetryHook):
    """Default telemetry that performs no operation."""

    def record_node(self, log: NodeLog) -> None:  # pragma: no cover - intentionally empty
        return None

    def record_error(self, log: NodeLog, exc: Exception) -> None:  # pragma: no cover
        return None


class CompositeTelemetryHook(TelemetryHook):
    """Fan-out hook that delegates to multiple hooks."""

    def __init__(self, hooks: list[TelemetryHook] | None = None) -> None:
        self._hooks = hooks or []

    def record_node(self, log: NodeLog) -> None:
        for hook in self._hooks:
            hook.record_node(log)

    def record_error(self, log: NodeLog, exc: Exception) -> None:
        for hook in self._hooks:
            hook.record_error(log, exc)
