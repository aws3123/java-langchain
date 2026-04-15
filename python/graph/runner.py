"""Simple executor that runs nodes sequentially to simulate LangGraph."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from time import perf_counter

from schemas.enums import RAGStatus, TaskStatus, Tier
from schemas.log import NodeLog
from schemas.request import ReviewRequest
from schemas.result import Recommendation, ReviewResult, RiskBreakdown

from graph.state import GraphState, NodeContext
from services.log_service import LogService
from services.task_service import TaskService
from telemetry.hooks import TelemetryHook
from tools.registry import ToolRegistry


@dataclass(slots=True)
class RunnerConfig:
    registry: ToolRegistry
    log_service: LogService
    telemetry: TelemetryHook
    task_service: TaskService | None = None


class GraphRunner:
    def __init__(
        self,
        nodes: list[tuple[str, Callable[[GraphState, NodeContext], GraphState]]],
        config: RunnerConfig,
    ) -> None:
        self._nodes = nodes
        self._config = config

    def count_nodes(self) -> int:
        return len(self._nodes)

    def run(self, request: ReviewRequest) -> ReviewResult:
        state: GraphState = {"task_id": str(request.taskId), "request": request.model_dump(by_alias=True)}
        context = NodeContext(
            task_id=state["task_id"],
            registry=self._config.registry,
            task_service=self._config.task_service,
            telemetry=self._config.telemetry,
        )
        for name, node in self._nodes:
            start = perf_counter()
            input_snapshot = state.copy()
            try:
                state = node(state, context)
                status = "SUCCEEDED"
            except Exception as exc:
                status = "FAILED"
                self._append_log(name, context.task_id, input_snapshot, {"error": str(exc)}, start, status)
                raise
            self._append_log(name, context.task_id, input_snapshot, state.copy(), start, status)
        return self._build_result(request, state)

    def _append_log(
        self,
        node_name: str,
        task_id: str,
        node_input: dict,
        node_output: dict,
        started_at: float,
        status: str,
    ) -> None:
        duration_ms = int((perf_counter() - started_at) * 1000)
        log = NodeLog(
            task_id=task_id,
            node=node_name,
            input=node_input,
            output=node_output,
            duration_ms=duration_ms,
            status=status,
            timestamp=datetime.now(UTC),
        )
        self._config.log_service.append(log)

    def _build_result(self, request: ReviewRequest, state: GraphState) -> ReviewResult:
        breakdown_models: list[RiskBreakdown] = []
        for item in state.get("breakdown", []) or []:
            if isinstance(item, RiskBreakdown):
                breakdown_models.append(item)
                continue
            score = item.get("score", 0)
            if 0 <= score <= 1:
                score = int(round(score * 100))
            else:
                score = int(round(score))
            breakdown_models.append(
                RiskBreakdown(
                    dimension=item.get("dimension", "unknown"),
                    score=score,
                )
            )

        risk_score = state.get("risk_score", 50)
        if 0 <= risk_score <= 1:
            risk_score = int(round(risk_score * 100))
        else:
            risk_score = int(round(risk_score))

        need_human_review = bool(state.get("need_human_review", False))
        task_status = TaskStatus.NEED_REVIEW if need_human_review else TaskStatus.SUCCEEDED

        return ReviewResult(
            taskId=state["task_id"],
            status=task_status,
            riskScore=risk_score,
            riskBreakdown=breakdown_models,
            recommendations=[
                Recommendation(title="summary", detail=state.get("summary", "No summary"))
            ],
            reportUrl=f"https://reports.local/{state['task_id']}.json",
            needHumanReview=need_human_review,
            ragStatus=state.get("rag_status", RAGStatus.NORMAL),
            tier=state.get("tier", Tier.LLM_ENHANCED),
            traceId=request.traceId or f"trace-{state['task_id']}",
            mode=request.mode.value,
        )
