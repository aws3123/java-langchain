"""Pydantic models describing incoming review requests."""

from uuid import UUID, uuid4
from typing import Optional, List, Dict

from pydantic import BaseModel, Field

from .enums import HandoffDecision, ReviewMode


class ReviewFileChange(BaseModel):
    path: str
    diff: str


class ReviewRequest(BaseModel):
    taskId: UUID = Field(default_factory=uuid4)
    projectId: str
    repo: str
    branch: str
    diffUrl: Optional[str] = None
    files: List[ReviewFileChange]
    mode: ReviewMode
    riskPreferences: Dict[str, float] = Field(default_factory=dict)
    metadata: Dict[str, str] = Field(default_factory=dict)
    traceId: Optional[str] = None

    model_config = {
        "populate_by_name": True,
        "arbitrary_types_allowed": False,
    }


class HandoffRequest(BaseModel):
    decision: HandoffDecision
    operator: str
    comment: Optional[str] = None
