"""End-to-end graph pipeline tests using real node wiring."""

from __future__ import annotations

from app.dependencies import _build_graph_runner
from repositories.log_repository import InMemoryLogRepository
from repositories.task_repository import InMemoryTaskRepository
from schemas.enums import ReviewMode, TaskStatus
from schemas.request import ReviewRequest
from services.log_service import LogService
from services.task_service import TaskService
from telemetry.hooks import NoOpTelemetry
from tools.registry import build_default_registry


NODE_COUNT = 6


def make_request() -> ReviewRequest:
    return ReviewRequest(
        projectId="demo",
        repo="git@example/demo.git",
        branch="main",
        files=[
            {
                "path": "app/controller/user_controller.py",
                "diff": "DELETE FROM users WHERE id = 1\n@Deprecated",
            },
            {
                "path": "config/application.yml",
                "diff": "feature: true",
            },
        ],
        mode=ReviewMode.SYNC,
        riskPreferences={},
        metadata={"service": "review"},
    )


def test_pipeline_returns_structured_result_and_logs_all_nodes():
    task_service = TaskService(InMemoryTaskRepository())
    log_service = LogService(InMemoryLogRepository(), telemetry=NoOpTelemetry())
    registry = build_default_registry()

    runner = _build_graph_runner(
        task_service=task_service,
        log_service=log_service,
        telemetry=NoOpTelemetry(),
        registry=registry,
    )

    request = make_request()
    result = runner.run(request)

    assert result.status == TaskStatus.NEED_REVIEW
    assert result.needHumanReview is True
    assert 0 <= result.riskScore <= 100
    assert len(result.riskBreakdown) == 3
    assert len(result.recommendations) >= 1
    assert result.reportUrl and result.reportUrl.endswith(f"/{result.taskId}.json")

    logs = log_service.list_by_task(result.taskId)
    assert len(logs) == NODE_COUNT
    assert [log.node for log in logs] == [
        "diff",
        "classifier",
        "rules",
        "rag",
        "scoring",
        "report",
    ]
    assert all(log.status == "SUCCEEDED" for log in logs)
