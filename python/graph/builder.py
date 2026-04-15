"""Builder for composing LangGraph pipelines with telemetry and logging."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import List, Tuple

from graph.state import GraphState, NodeContext
from graph.runner import GraphRunner, RunnerConfig
from services.log_service import LogService
from services.task_service import TaskService
from telemetry.hooks import TelemetryHook
from tools.registry import ToolRegistry

NodeFn = Callable[[GraphState, NodeContext], GraphState]


@dataclass(slots=True)
class BuilderConfig:
    registry: ToolRegistry
    log_service: LogService
    telemetry: TelemetryHook
    task_service: TaskService | None


class GraphBuilder:
    """Incrementally constructs GraphRunner pipelines."""

    def __init__(
        self,
        registry: ToolRegistry,
        log_service: LogService,
        telemetry: TelemetryHook,
        task_service: TaskService | None = None,
    ) -> None:
        self._config = BuilderConfig(registry, log_service, telemetry, task_service)
        self._nodes: List[Tuple[str, NodeFn]] = []

    def add_node(self, name: str, fn: NodeFn) -> GraphBuilder:
        self._nodes.append((name, fn))
        return self

    def build(self) -> GraphRunner:
        if not self._nodes:
            raise ValueError("GraphBuilder requires at least one node to build a runner")
        config = RunnerConfig(
            registry=self._config.registry,
            log_service=self._config.log_service,
            telemetry=self._config.telemetry,
            task_service=self._config.task_service,
        )
        return GraphRunner(nodes=self._nodes.copy(), config=config)
