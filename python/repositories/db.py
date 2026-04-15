"""Database and external client helpers for Stage C repositories."""

from __future__ import annotations

import json

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from config.settings import AppSettings


def get_engine(settings: AppSettings | None = None):
    settings = settings or AppSettings()
    return create_engine(settings.mysql_url, pool_pre_ping=True)


def get_session_factory(settings: AppSettings | None = None):
    engine = get_engine(settings)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_session(settings: AppSettings | None = None) -> Session:
    factory = get_session_factory(settings)
    return factory()


def get_redis_client(settings: AppSettings | None = None):
    from redis import Redis

    settings = settings or AppSettings()
    return Redis.from_url(settings.redis_url, decode_responses=True)


def get_minio_client(settings: AppSettings | None = None):
    from minio import Minio

    settings = settings or AppSettings()
    endpoint = settings.minio_endpoint.replace("http://", "").replace("https://", "")
    secure = settings.minio_endpoint.startswith("https://")
    return Minio(endpoint, access_key=settings.minio_access_key, secret_key=settings.minio_secret_key, secure=secure)


def get_pgvector_engine(settings: AppSettings | None = None):
    settings = settings or AppSettings()
    return create_engine(settings.vector_db_url, pool_pre_ping=True)


def search_incidents_pgvector(query: str, top_k: int, settings: AppSettings | None = None) -> list[dict]:
    settings = settings or AppSettings()
    engine = get_pgvector_engine(settings)
    sql = text(
        f"""
        SELECT title, snippet, score
        FROM {settings.pgvector_table}
        ORDER BY score DESC
        LIMIT :top_k
        """
    )
    with engine.connect() as conn:
        rows = conn.execute(sql, {"top_k": top_k}).mappings().all()
    return [dict(row) for row in rows]


def cache_task_snapshot(task_id: str, payload: dict, settings: AppSettings | None = None) -> None:
    client = get_redis_client(settings)
    client.set(f"task:{task_id}", json.dumps(payload, ensure_ascii=False), ex=86400)


def get_cached_task_snapshot(task_id: str, settings: AppSettings | None = None) -> dict | None:
    client = get_redis_client(settings)
    raw = client.get(f"task:{task_id}")
    if not raw:
        return None
    return json.loads(raw)
