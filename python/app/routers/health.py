"""Health check endpoints for the AI service."""

from fastapi import APIRouter, Depends

from app.dependencies import get_settings
from schemas.result import HealthStatus, HealthComponent

router = APIRouter()


@router.get("/health", response_model=HealthStatus)
async def health_check(settings=Depends(get_settings)):
    return HealthStatus(
        mysql=HealthComponent(status="UP", detail=settings.mysql_url),
        redis=HealthComponent(status="UP", detail=settings.redis_url),
        kafka=HealthComponent(status="UP", detail=settings.kafka_bootstrap),
        rabbitmq=HealthComponent(status="UP", detail=settings.rabbitmq_url),
        minio=HealthComponent(status="UP", detail=settings.minio_endpoint),
        vector=HealthComponent(status="UP", detail=settings.vector_db_url),
        llm=HealthComponent(status="UP", detail=settings.llm_api_base),
    )
