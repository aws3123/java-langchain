from functools import lru_cache
from threading import RLock

from fastapi import Request

from config.settings import AppSettings
from graph.builder import GraphBuilder
from graph.nodes import (
    analyze_diff,
    classify_changes,
    run_rag,
    run_rule_checks,
    score_risks,
    summarize,
)
from graph.runner import GraphRunner
from repositories.log_repository import InMemoryLogRepository
from repositories.log_repository_sql import SQLLogRepository
from repositories.result_repository import InMemoryResultRepository
from repositories.result_repository_sql import SQLResultRepository
from repositories.task_repository import InMemoryTaskRepository
from repositories.task_repository_sql import SQLTaskRepository
from services.ai_service import AIService
from services.log_service import LogService
from services.result_service import ResultService
from services.task_service import TaskService
from telemetry.hooks import LoggingTelemetryHook, NoOpTelemetry, TelemetryHook
from tools.registry import ToolRegistry, build_default_registry


@lru_cache
def get_settings() -> AppSettings:
    return AppSettings()


_repo_lock = RLock()
_task_repo: InMemoryTaskRepository | SQLTaskRepository | None = None
_result_repo: InMemoryResultRepository | SQLResultRepository | None = None
_log_repo: InMemoryLogRepository | SQLLogRepository | None = None


def _get_task_repo() -> InMemoryTaskRepository | SQLTaskRepository:
    global _task_repo
    with _repo_lock:
        if _task_repo is None:
            settings = get_settings()
            _task_repo = SQLTaskRepository() if settings.persistence_backend == "sql" else InMemoryTaskRepository()
        return _task_repo


def _get_result_repo() -> InMemoryResultRepository | SQLResultRepository:
    global _result_repo
    with _repo_lock:
        if _result_repo is None:
            settings = get_settings()
            _result_repo = SQLResultRepository() if settings.persistence_backend == "sql" else InMemoryResultRepository()
        return _result_repo


def _get_log_repo() -> InMemoryLogRepository | SQLLogRepository:
    global _log_repo
    with _repo_lock:
        if _log_repo is None:
            settings = get_settings()
            _log_repo = SQLLogRepository() if settings.persistence_backend == "sql" else InMemoryLogRepository()
        return _log_repo


def get_task_service() -> TaskService:
    return TaskService(_get_task_repo())


def get_result_service() -> ResultService:
    return ResultService(_get_result_repo())


def _create_log_service(telemetry: TelemetryHook | None = None) -> LogService:
    return LogService(_get_log_repo(), telemetry=telemetry or NoOpTelemetry())


def get_log_service() -> LogService:
    return _create_log_service()


def _build_graph_runner(
    task_service: TaskService,
    log_service: LogService,
    telemetry: TelemetryHook | None = None,
    registry: ToolRegistry | None = None,
) -> GraphRunner:
    registry = registry or build_default_registry()
    builder = GraphBuilder(
        registry=registry,
        log_service=log_service,
        telemetry=telemetry or NoOpTelemetry(),
        task_service=task_service,
    )
    builder.add_node("diff", analyze_diff)
    builder.add_node("classifier", classify_changes)
    builder.add_node("rules", run_rule_checks)
    builder.add_node("rag", run_rag)
    builder.add_node("scoring", score_risks)
    builder.add_node("report", summarize)
    return builder.build()


def _resolve_telemetry(settings: AppSettings) -> TelemetryHook:
    if settings.telemetry_backend == "noop":
        return NoOpTelemetry()
    return LoggingTelemetryHook()


def get_ai_service() -> AIService:
    settings = get_settings()
    task_service = get_task_service()
    result_service = get_result_service()
    telemetry = _resolve_telemetry(settings)
    log_service = _create_log_service(telemetry=telemetry)
    runner = _build_graph_runner(
        task_service=task_service,
        log_service=log_service,
        telemetry=telemetry,
    )
    return AIService(task_service, result_service, runner.run)


def get_trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "unknown")
