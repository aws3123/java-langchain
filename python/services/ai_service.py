"""Coordinates LangGraph execution, tool invocation, and result persistence."""

from __future__ import annotations

from typing import Callable

from schemas.request import ReviewRequest
from schemas.result import ReviewResult

from services.result_service import ResultService
from services.task_service import TaskService


class AIService:
    def __init__(
        self,
        task_service: TaskService,
        result_service: ResultService,
        runner: Callable[[ReviewRequest], ReviewResult],
    ) -> None:
        self._task_service = task_service
        self._result_service = result_service
        self._runner = runner

    def run_sync(self, request: ReviewRequest) -> ReviewResult:
        task = self._task_service.enqueue(request)
        self._task_service.mark_processing(task.id)
        try:
            result = self._runner(request)
            self._result_service.save(result)
            self._task_service.complete(task.id)
            return result
        except Exception as exc:  # pragma: no cover - re-raise after marking failure
            self._task_service.fail(task.id, reason=str(exc))
            raise

    def run_async(self, request: ReviewRequest, enqueue: Callable[[dict], None]) -> str:
        task = self._task_service.enqueue(request)
        enqueue(request.model_dump(by_alias=True))
        return task.id

    def process_task(self, task_id: str, request: ReviewRequest) -> ReviewResult:
        self._task_service.mark_processing(task_id)
        try:
            result = self._runner(request)
            self._result_service.save(result)
            self._task_service.complete(task_id)
            return result
        except Exception as exc:  # pragma: no cover
            self._task_service.fail(task_id, reason=str(exc))
            raise
