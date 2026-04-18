"""Schemas representing review results and scoring details."""

from typing import List

from pydantic import BaseModel, Field

from .enums import RAGStatus, TaskStatus, Tier


class RiskBreakdown(BaseModel):
    dimension: str
    score: int = Field(ge=0, le=100)


class Recommendation(BaseModel):
    title: str
    detail: str


class ReviewResult(BaseModel):
    taskId: str
    status: TaskStatus
    riskScore: int = Field(ge=0, le=100)
    riskBreakdown: List[RiskBreakdown] = Field(default_factory=list)
    recommendations: List[Recommendation] = Field(default_factory=list)
    reportUrl: str | None = None
    needHumanReview: bool = False
    ragStatus: RAGStatus = RAGStatus.NORMAL
    tier: Tier = Tier.LLM_ENHANCED
    traceId: str
    mode: str

    model_config = {
        "populate_by_name": True,
    }


class HealthComponent(BaseModel):
    status: str
    detail: str | None = None


class HealthStatus(BaseModel):
    overall: str
    mysql: HealthComponent
    redis: HealthComponent
    kafka: HealthComponent
    rabbitmq: HealthComponent
    minio: HealthComponent
    vector: HealthComponent
    llm: HealthComponent
