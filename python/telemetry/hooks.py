"""Telemetry hook abstractions for logging LangGraph node activity."""

from __future__ import annotations

import logging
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


class LoggingTelemetryHook(TelemetryHook):
    """Telemetry hook writing node execution events to standard logging."""

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self._logger = logger or logging.getLogger("telemetry.node")

    def record_node(self, log: NodeLog) -> None:
        self._logger.info(
            "node_execution",
            extra={
                "trace_id": "-",
                "task_id": log.task_id,
                "node": log.node,
                "status": log.status,
                "duration_ms": log.duration_ms,
            },
        )

    def record_error(self, log: NodeLog, exc: Exception) -> None:
        self._logger.error(
            "node_execution_error",
            extra={
                "trace_id": "-",
                "task_id": log.task_id,
                "node": log.node,
                "status": log.status,
                "duration_ms": log.duration_ms,
                "error": str(exc),
            },
        )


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
