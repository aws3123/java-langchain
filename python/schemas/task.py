"""Schemas describing review tasks tracked in persistence layers."""

from pydantic import BaseModel

from .enums import ReviewMode, TaskStatus


class ReviewTask(BaseModel):
    """Represents metadata about a queued or running task."""

    id: str
    project_id: str
    status: TaskStatus
    payload: dict
    mode: ReviewMode
    retry_count: int = 0
    trace_id: str

    model_config = {
        "populate_by_name": True,
    }
