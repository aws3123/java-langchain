"""Schemas for structured telemetry logs produced during graph execution."""

from datetime import datetime

from pydantic import BaseModel


class NodeLog(BaseModel):
    """Represents the telemetry emitted for each LangGraph node run."""

    task_id: str
    node: str
    input: dict
    output: dict
    duration_ms: int
    status: str
    timestamp: datetime

    model_config = {
        "populate_by_name": True,
    }
