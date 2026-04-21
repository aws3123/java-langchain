# Python Health Real Probing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `/ai/health` 从固定回显改造为真实依赖探活，满足“任一必检依赖失败即 503”并新增 `overall` 状态。

**Architecture:** 在现有 `app/routers/health.py` 中引入逐组件探测私有函数并统一聚合 `overall`，保持单路由入口，避免引入新服务层复杂度。探测复用 `repositories/db.py` 既有客户端工厂与 `httpx`，统一 3s 超时；`MQ_BACKEND=inmemory` 时将 `kafka/rabbitmq` 标记为 `SKIPPED` 且不影响 `overall`。

**Tech Stack:** FastAPI, Pydantic, SQLAlchemy, redis-py, kafka-python, aio-pika, minio, httpx, pytest

---

## File Structure

- Modify: `D:/Pro/.worktrees/python-ai/python/schemas/result.py`
  - 扩展健康响应模型，增加 `overall` 与 `SKIPPED` 状态语义。
- Modify: `D:/Pro/.worktrees/python-ai/python/app/routers/health.py`
  - 实现七项真实探测、状态聚合、503 返回。
- Create: `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`
  - 覆盖健康路由成功/失败/MQ跳过/LLM失败等核心场景。
- Modify: `D:/Pro/.worktrees/python-ai/python/README.md`
  - 更新 `/ai/health` 语义说明（overall、503、SKIPPED）与测试命令。

---

### Task 1: 先写健康路由失败测试锁定目标行为

**Files:**
- Create: `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`
- Test: `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`

- [ ] **Step 1: 新建健康路由测试文件并写 4 个失败测试**

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _mock_component(status: str, detail: str = "") -> dict:
    return {"status": status, "detail": detail}


def test_health_returns_200_and_overall_up_when_all_required_components_up(monkeypatch):
    from app.routers import health as health_router

    monkeypatch.setattr(health_router, "_check_mysql", lambda settings: _mock_component("UP", "mysql ok"))
    monkeypatch.setattr(health_router, "_check_redis", lambda settings: _mock_component("UP", "redis ok"))
    monkeypatch.setattr(health_router, "_check_kafka", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_rabbitmq", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_minio", lambda settings: _mock_component("UP", "minio ok"))
    monkeypatch.setattr(health_router, "_check_vector", lambda settings: _mock_component("UP", "vector ok"))
    monkeypatch.setattr(health_router, "_check_llm", lambda settings: _mock_component("UP", "llm ok"))

    response = client.get("/ai/health")

    assert response.status_code == 200
    body = response.json()
    assert body["overall"] == "UP"


def test_health_returns_503_when_mysql_is_down(monkeypatch):
    from app.routers import health as health_router

    monkeypatch.setattr(health_router, "_check_mysql", lambda settings: _mock_component("DOWN", "connect timeout"))
    monkeypatch.setattr(health_router, "_check_redis", lambda settings: _mock_component("UP", "redis ok"))
    monkeypatch.setattr(health_router, "_check_kafka", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_rabbitmq", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_minio", lambda settings: _mock_component("UP", "minio ok"))
    monkeypatch.setattr(health_router, "_check_vector", lambda settings: _mock_component("UP", "vector ok"))
    monkeypatch.setattr(health_router, "_check_llm", lambda settings: _mock_component("UP", "llm ok"))

    response = client.get("/ai/health")

    assert response.status_code == 503
    body = response.json()
    assert body["overall"] == "DOWN"
    assert body["mysql"]["status"] == "DOWN"


def test_health_marks_kafka_and_rabbitmq_skipped_when_mq_backend_inmemory(monkeypatch):
    from app.routers import health as health_router

    monkeypatch.setattr(health_router, "_check_mysql", lambda settings: _mock_component("UP", "mysql ok"))
    monkeypatch.setattr(health_router, "_check_redis", lambda settings: _mock_component("UP", "redis ok"))
    monkeypatch.setattr(health_router, "_check_kafka", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_rabbitmq", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_minio", lambda settings: _mock_component("UP", "minio ok"))
    monkeypatch.setattr(health_router, "_check_vector", lambda settings: _mock_component("UP", "vector ok"))
    monkeypatch.setattr(health_router, "_check_llm", lambda settings: _mock_component("UP", "llm ok"))

    response = client.get("/ai/health")

    assert response.status_code == 200
    body = response.json()
    assert body["kafka"]["status"] == "SKIPPED"
    assert body["rabbitmq"]["status"] == "SKIPPED"


def test_health_returns_503_when_llm_probe_fails(monkeypatch):
    from app.routers import health as health_router

    monkeypatch.setattr(health_router, "_check_mysql", lambda settings: _mock_component("UP", "mysql ok"))
    monkeypatch.setattr(health_router, "_check_redis", lambda settings: _mock_component("UP", "redis ok"))
    monkeypatch.setattr(health_router, "_check_kafka", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_rabbitmq", lambda settings: _mock_component("SKIPPED", "mq_backend=inmemory"))
    monkeypatch.setattr(health_router, "_check_minio", lambda settings: _mock_component("UP", "minio ok"))
    monkeypatch.setattr(health_router, "_check_vector", lambda settings: _mock_component("UP", "vector ok"))
    monkeypatch.setattr(health_router, "_check_llm", lambda settings: _mock_component("DOWN", "llm timeout"))

    response = client.get("/ai/health")

    assert response.status_code == 503
    body = response.json()
    assert body["overall"] == "DOWN"
    assert body["llm"]["status"] == "DOWN"
```

- [ ] **Step 2: 运行单测确认红灯**

Run:
```bash
uv run pytest tests/app/test_health_route.py -q
```

Expected:
- FAIL（当前 `HealthStatus` 无 `overall`，且路由尚未真实探测/503 语义）。

- [ ] **Step 3: 提交测试基线（红灯提交）**

```bash
git add tests/app/test_health_route.py
git commit -m "test: define real probing behavior for health endpoint"
```

---

### Task 2: 扩展健康响应模型支持 overall 与 SKIPPED

**Files:**
- Modify: `D:/Pro/.worktrees/python-ai/python/schemas/result.py`
- Test: `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`

- [ ] **Step 1: 修改 `HealthStatus` 与 `HealthComponent` 模型**

```python
class HealthComponent(BaseModel):
    status: str  # UP | DOWN | SKIPPED
    detail: str | None = None


class HealthStatus(BaseModel):
    overall: str  # UP | DEGRADED | DOWN
    mysql: HealthComponent
    redis: HealthComponent
    kafka: HealthComponent
    rabbitmq: HealthComponent
    minio: HealthComponent
    vector: HealthComponent
    llm: HealthComponent
```

- [ ] **Step 2: 运行测试确认仍红灯（行为仍未实现）**

Run:
```bash
uv run pytest tests/app/test_health_route.py -q
```

Expected:
- FAIL 但不再是 `overall` 字段缺失类型错误，转为路由行为不符合预期。

- [ ] **Step 3: 提交 schema 变更**

```bash
git add schemas/result.py
git commit -m "feat: extend health schema with overall and skipped status"
```

---

### Task 3: 实现 health 路由真实探测与 503 语义

**Files:**
- Modify: `D:/Pro/.worktrees/python-ai/python/app/routers/health.py`
- Test: `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`

- [ ] **Step 1: 在路由中加入探测辅助函数与聚合函数（最小实现）**

```python
from __future__ import annotations

import asyncio
from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.dependencies import get_settings
from config.settings import AppSettings
from repositories.db import get_engine, get_minio_client, get_pgvector_engine, get_redis_client
from schemas.result import HealthComponent, HealthStatus

router = APIRouter()

TIMEOUT_SECONDS = 3


def _safe_detail(exc: Exception) -> str:
    msg = str(exc)
    return msg[:200]


def _up(detail: str) -> HealthComponent:
    return HealthComponent(status="UP", detail=detail)


def _down(detail: str) -> HealthComponent:
    return HealthComponent(status="DOWN", detail=detail)


def _skipped(detail: str) -> HealthComponent:
    return HealthComponent(status="SKIPPED", detail=detail)


def _check_mysql(settings: AppSettings) -> HealthComponent:
    try:
        engine = get_engine(settings)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return _up("mysql connected")
    except Exception as exc:
        return _down(f"mysql error: {_safe_detail(exc)}")


def _check_redis(settings: AppSettings) -> HealthComponent:
    try:
        client = get_redis_client(settings)
        client.ping()
        return _up("redis pong")
    except Exception as exc:
        return _down(f"redis error: {_safe_detail(exc)}")


def _check_kafka(settings: AppSettings) -> HealthComponent:
    if settings.mq_backend != "kafka":
        return _skipped(f"mq_backend={settings.mq_backend}")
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
        return _down(f"kafka error: {_safe_detail(exc)}")


def _check_rabbitmq(settings: AppSettings) -> HealthComponent:
    if settings.mq_backend != "rabbitmq":
        return _skipped(f"mq_backend={settings.mq_backend}")

    async def _probe() -> None:
        from aio_pika import connect_robust

        conn = await connect_robust(settings.rabbitmq_url, timeout=TIMEOUT_SECONDS)
        await conn.close()

    try:
        asyncio.run(_probe())
        return _up("rabbitmq connected")
    except Exception as exc:
        return _down(f"rabbitmq error: {_safe_detail(exc)}")


def _check_minio(settings: AppSettings) -> HealthComponent:
    try:
        client = get_minio_client(settings)
        client.bucket_exists(settings.minio_bucket)
        return _up("minio reachable")
    except Exception as exc:
        return _down(f"minio error: {_safe_detail(exc)}")


def _check_vector(settings: AppSettings) -> HealthComponent:
    try:
        engine = get_pgvector_engine(settings)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return _up("vector connected")
    except Exception as exc:
        return _down(f"vector error: {_safe_detail(exc)}")


def _normalize_base_url(raw: str) -> str:
    return raw.rstrip("/")


def _check_llm(settings: AppSettings) -> HealthComponent:
    base = _normalize_base_url(settings.llm_api_base)
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
            r = client.get(f"{base}/models")
            if r.status_code < 500:
                return _up(f"llm reachable: {r.status_code}")
            r2 = client.get(f"{base}/")
            if r2.status_code < 500:
                return _up(f"llm reachable: {r2.status_code}")
            return _down(f"llm status error: {r.status_code}/{r2.status_code}")
    except Exception as exc:
        return _down(f"llm error: {_safe_detail(exc)}")


def _compute_overall(components: dict[str, HealthComponent]) -> str:
    for comp in components.values():
        if comp.status == "DOWN":
            return "DOWN"
    return "UP"
```

- [ ] **Step 2: 改造 `/health` 路由返回 JSONResponse 并控制 200/503**

```python
@router.get("/health", response_model=HealthStatus)
async def health_check(settings=Depends(get_settings)):
    components = {
        "mysql": _check_mysql(settings),
        "redis": _check_redis(settings),
        "kafka": _check_kafka(settings),
        "rabbitmq": _check_rabbitmq(settings),
        "minio": _check_minio(settings),
        "vector": _check_vector(settings),
        "llm": _check_llm(settings),
    }
    overall = _compute_overall(components)

    payload = HealthStatus(overall=overall, **components).model_dump()
    status_code = 200 if overall == "UP" else 503
    return JSONResponse(status_code=status_code, content=payload)
```

- [ ] **Step 3: 运行新增健康路由测试并确认绿灯**

Run:
```bash
uv run pytest tests/app/test_health_route.py -q
```

Expected:
- PASS（4 个用例全部通过）。

- [ ] **Step 4: 补跑 app 路由回归测试**

Run:
```bash
uv run pytest tests/app -q
```

Expected:
- PASS，`test_review_routes.py` 不受影响。

- [ ] **Step 5: 提交健康路由实现**

```bash
git add app/routers/health.py tests/app/test_health_route.py
git commit -m "feat: implement real dependency probing for health endpoint"
```

---

### Task 4: 更新 README 健康语义与验证命令

**Files:**
- Modify: `D:/Pro/.worktrees/python-ai/python/README.md`

- [ ] **Step 1: 更新健康检查说明（状态语义）**

在 `README.md` 的 API/运行说明附近追加如下内容：

```markdown
## 健康检查语义（P0-3）
- `GET /ai/health` 执行真实依赖探测：`mysql/redis/kafka/rabbitmq/minio/vector/llm`
- 返回体包含 `overall` 与各组件状态：`UP | DOWN | SKIPPED`
- 任一必检依赖失败时返回 `503`
- 当 `MQ_BACKEND=inmemory` 时，`kafka` 与 `rabbitmq` 返回 `SKIPPED`，不影响 `overall`
```

- [ ] **Step 2: 更新测试命令示例**

```markdown
uv run pytest tests/app/test_health_route.py -q
uv run pytest tests/app -q
```

- [ ] **Step 3: 提交 README 更新**

```bash
git add README.md
git commit -m "docs: document real probing semantics for health endpoint"
```

---

### Task 5: 最终回归与交付核对

**Files:**
- Modify: （无代码新增，执行验证）

- [ ] **Step 1: 运行目标测试集最终确认**

Run:
```bash
uv run pytest tests/app/test_health_route.py tests/app/test_review_routes.py -q
```

Expected:
- PASS，健康路由与既有 review 路由均通过。

- [ ] **Step 2: 检查改动集合是否符合 spec 范围**

Run:
```bash
git status --short
git diff --name-only HEAD~4..HEAD
```

Expected:
- 改动仅涉及：`schemas/result.py`、`app/routers/health.py`、`tests/app/test_health_route.py`、`README.md`（以及本轮必要提交元数据）。

- [ ] **Step 3: 若工作区干净则不再新增提交**

Run:
```bash
git status
```

Expected:
- `working tree clean`（或仅存在明确允许的非本任务文件变更，不做额外提交）。

---

## Self-Review

1. **Spec coverage:**
   - 七项依赖真实探测：Task 3 全覆盖。
   - 任一失败返回 503：Task 3 覆盖。
   - `overall` 字段：Task 2/3 覆盖。
   - MQ `SKIPPED` 语义：Task 1/3 覆盖。
   - LLM 真实 HTTP 探测：Task 3 覆盖。
   - 统一 3s 超时：Task 3 覆盖。
   - 文档同步：Task 4 覆盖。

2. **Placeholder scan:**
   - 已避免 TBD/TODO；每步含明确代码/命令/预期。

3. **Type consistency:**
   - `HealthStatus.overall`、`HealthComponent.status`、`UP/DOWN/SKIPPED` 命名在测试、模型、路由中保持一致。
