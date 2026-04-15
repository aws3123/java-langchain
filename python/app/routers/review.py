"""Review orchestration endpoints for AI-driven analysis."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import (
    get_ai_service,
    get_log_service,
    get_result_service,
    get_task_service,
    get_trace_id,
)
from mq.bus import get_producer
from schemas.request import ReviewRequest
from schemas.result import ReviewResult

router = APIRouter()


@router.post("/review/sync", response_model=ReviewResult)
async def review_sync(
    request: ReviewRequest,
    ai_service=Depends(get_ai_service),
    trace_id: str = Depends(get_trace_id),
):
    request.traceId = trace_id
    return ai_service.run_sync(request)


@router.post("/review/async", response_model=dict)
async def review_async(
    request: ReviewRequest,
    ai_service=Depends(get_ai_service),
    trace_id: str = Depends(get_trace_id),
):
    request.traceId = trace_id
    producer = get_producer()
    task_id = ai_service.run_async(request, enqueue=producer.send)
    return {"taskId": task_id, "status": "QUEUED"}


@router.get("/review/tasks/{task_id}")
def get_task(task_id: str, task_service=Depends(get_task_service), result_service=Depends(get_result_service)):
    task = task_service.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    result = result_service.get(task_id)
    return {"task": task, "result": result}


@router.get("/review/logs/{task_id}")
def get_logs(task_id: str, log_service=Depends(get_log_service)):
    logs = log_service.list_by_task(task_id)
    if not logs:
        raise HTTPException(status_code=404, detail="Logs not found")
    return logs
