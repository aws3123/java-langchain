"""TaskService unit tests."""

from __future__ import annotations

from repositories.task_repository import InMemoryTaskRepository
from schemas.enums import ReviewMode, TaskStatus
from schemas.request import ReviewRequest
from services.task_service import TaskService


def build_request() -> ReviewRequest:
    return ReviewRequest(
        projectId="demo",
        repo="git@example.com/demo.git",
        branch="main",
        files=[],
        mode=ReviewMode.SYNC,
    )


def test_enqueue_and_complete_flow():
    repo = InMemoryTaskRepository()
    service = TaskService(repo)
    request = build_request()

    task = service.enqueue(request)
    assert task.status == TaskStatus.QUEUED

    service.mark_processing(task.id)
    assert service.get(task.id).status == TaskStatus.PROCESSING

    service.complete(task.id)
    assert service.get(task.id).status == TaskStatus.SUCCEEDED


def test_fail_records_reason_in_payload():
    repo = InMemoryTaskRepository()
    service = TaskService(repo)
    task = service.enqueue(build_request())

    service.fail(task.id, reason="timeout")
    failed = service.get(task.id)
    assert failed.status == TaskStatus.FAILED
    assert failed.payload["errorReason"] == "timeout"
