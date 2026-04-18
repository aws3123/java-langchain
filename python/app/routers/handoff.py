"""Endpoints handling AI-generated review handoff to other services."""

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_result_service, get_task_service
from schemas.request import HandoffRequest

router = APIRouter()


@router.get("/review/handoff/{task_id}")
@router.get("/handoff/{task_id}")
def get_handoff(task_id: str, result_service=Depends(get_result_service), task_service=Depends(get_task_service)):
    task = task_service.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    result = result_service.get(task_id)
    return {
        "taskId": task.id,
        "status": task.status,
        "reportUrl": result.reportUrl if result else None,
    }


@router.post("/review/handoff/{task_id}")
def submit_handoff(task_id: str, request: HandoffRequest, task_service=Depends(get_task_service)):
    task = task_service.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        updated = task_service.handle_handoff(
            task_id,
            decision=request.decision,
            operator=request.operator,
            comment=request.comment,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "taskId": updated.id,
        "status": updated.status,
        "handoff": updated.payload.get("handoff", {}),
    }
