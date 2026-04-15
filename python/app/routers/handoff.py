"""Endpoints handling AI-generated review handoff to other services."""

from fastapi import APIRouter, Depends, HTTPException

from app.dependencies import get_result_service

router = APIRouter()


@router.get("/handoff/{task_id}")
def get_handoff(task_id: str, result_service=Depends(get_result_service)):
    result = result_service.get(task_id)
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")
    return {"reportUrl": result.reportUrl, "taskId": result.taskId}
