"""Health check endpoints for the AI service."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from typing import Any, Callable

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from config.settings import AppSettings
from schemas.result import HealthComponent, HealthStatus

router = APIRouter()

TIMEOUT_SECONDS = 3


def get_settings() -> AppSettings:
    return AppSettings()


def _safe_detail(exc: Exception, settings: AppSettings | None = None) -> str:
    msg = str(exc)
    if settings is not None:
        secrets = [
            settings.llm_api_key,
            settings.minio_secret_key,
        ]
        for secret in secrets:
            if secret:
                msg = msg.replace(secret, "***")
    return msg[:200]


def _up(detail: str) -> HealthComponent:
    return HealthComponent(status="UP", detail=detail)


def _down(detail: str) -> HealthComponent:
    return HealthComponent(status="DOWN", detail=detail)


def _skipped(detail: str) -> HealthComponent:
    return HealthComponent(status="SKIPPED", detail=detail)


def _run_sync_probe(name: str, probe: Callable[[], HealthComponent], settings: AppSettings) -> HealthComponent:
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(probe)
        try:
            return future.result(timeout=TIMEOUT_SECONDS)
        except FutureTimeoutError:
            return _down(f"{name} timeout after {TIMEOUT_SECONDS}s")
        except Exception as exc:  # pragma: no cover
            return _down(f"{name} error: {_safe_detail(exc, settings)}")


def _check_mysql(settings: AppSettings) -> HealthComponent:
    def _probe() -> HealthComponent:
        try:
            from repositories.db import get_engine
            from sqlalchemy import text

            engine = get_engine(settings)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return _up("mysql connected")
        except Exception as exc:
            return _down(f"mysql error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("mysql", _probe, settings)


def _check_redis(settings: AppSettings) -> HealthComponent:
    def _probe() -> HealthComponent:
        try:
            from repositories.db import get_redis_client

            client = get_redis_client(settings)
            client.ping()
            return _up("redis pong")
        except Exception as exc:
            return _down(f"redis error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("redis", _probe, settings)


def _check_kafka(settings: AppSettings) -> HealthComponent:
    if settings.mq_backend != "kafka":
        return _skipped(f"mq_backend={settings.mq_backend}")

    def _probe() -> HealthComponent:
        try:
            from kafka import KafkaProducer

            producer = KafkaProducer(
                bootstrap_servers=[item.strip() for item in settings.kafka_bootstrap.split(",") if item.strip()],
                request_timeout_ms=TIMEOUT_SECONDS * 1000,
            )
            ok = producer.bootstrap_connected()
            producer.close()
            if not ok:
                return _down("kafka bootstrap not connected")
            return _up("kafka connected")
        except Exception as exc:
            return _down(f"kafka error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("kafka", _probe, settings)


async def _check_rabbitmq(settings: AppSettings) -> HealthComponent:
    if settings.mq_backend != "rabbitmq":
        return _skipped(f"mq_backend={settings.mq_backend}")

    try:
        from aio_pika import connect_robust

        conn = await asyncio.wait_for(connect_robust(settings.rabbitmq_url, timeout=TIMEOUT_SECONDS), timeout=TIMEOUT_SECONDS)
        await conn.close()
        return _up("rabbitmq connected")
    except Exception as exc:
        return _down(f"rabbitmq error: {_safe_detail(exc, settings)}")


def _check_minio(settings: AppSettings) -> HealthComponent:
    def _probe() -> HealthComponent:
        try:
            from repositories.db import get_minio_client

            client = get_minio_client(settings)
            client.bucket_exists(settings.minio_bucket)
            return _up("minio reachable")
        except Exception as exc:
            return _down(f"minio error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("minio", _probe, settings)


def _check_vector(settings: AppSettings) -> HealthComponent:
    def _probe() -> HealthComponent:
        try:
            from repositories.db import get_pgvector_engine
            from sqlalchemy import text

            engine = get_pgvector_engine(settings)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return _up("vector connected")
        except Exception as exc:
            return _down(f"vector error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("vector", _probe, settings)


def _normalize_base_url(raw: str) -> str:
    return raw.rstrip("/")


def _check_llm(settings: AppSettings) -> HealthComponent:
    base = _normalize_base_url(settings.llm_api_base)

    def _probe() -> HealthComponent:
        try:
            with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
                first = client.get(f"{base}/models")
                if first.status_code < 500:
                    return _up(f"llm reachable: {first.status_code}")
                second = client.get(f"{base}/")
                if second.status_code < 500:
                    return _up(f"llm reachable: {second.status_code}")
                return _down(f"llm status error: {first.status_code}/{second.status_code}")
        except Exception as exc:
            return _down(f"llm error: {_safe_detail(exc, settings)}")

    return _run_sync_probe("llm", _probe, settings)


def _required_components(settings: AppSettings) -> list[str]:
    required = ["mysql", "redis", "minio", "vector", "llm"]
    if settings.mq_backend == "kafka":
        required.append("kafka")
    elif settings.mq_backend == "rabbitmq":
        required.append("rabbitmq")
    return required


def _to_component(value: Any) -> HealthComponent:
    if isinstance(value, HealthComponent):
        return value
    if isinstance(value, dict):
        return HealthComponent(**value)
    raise TypeError("Invalid health component payload")


def _compute_overall(components: dict[str, HealthComponent], settings: AppSettings) -> str:
    for name in _required_components(settings):
        if _to_component(components[name]).status == "DOWN":
            return "DOWN"
    return "UP"


async def _resolve_component(value: Any) -> HealthComponent:
    if asyncio.iscoroutine(value):
        value = await value
    return _to_component(value)


@router.get("/health", response_model=HealthStatus)
async def health_check(settings: AppSettings = Depends(get_settings)):
    components = {
        "mysql": await _resolve_component(_check_mysql(settings)),
        "redis": await _resolve_component(_check_redis(settings)),
        "kafka": await _resolve_component(_check_kafka(settings)),
        "rabbitmq": await _resolve_component(_check_rabbitmq(settings)),
        "minio": await _resolve_component(_check_minio(settings)),
        "vector": await _resolve_component(_check_vector(settings)),
        "llm": await _resolve_component(_check_llm(settings)),
    }
    overall = _compute_overall(components, settings)
    payload = HealthStatus(overall=overall, **components).model_dump()
    status_code = 200 if overall == "UP" else 503
    return JSONResponse(status_code=status_code, content=payload)
