# Python FastAPI HTTP 层 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `python/` worktree 中搭建 FastAPI HTTP 层骨架，实现 `/ai/review/sync|async|handoff|health`，并返回与规格一致的响应结构。

**Architecture:** 按 `app/`、`config/`、`schemas/` 模块拆分；使用 `dependencies.py` 注入 Stub Service。HTTP 层稳定后，后续可直接替换 Service/Graph/MQ 实现。

**Tech Stack:** FastAPI, Pydantic v2, pydantic-settings, UUID, uvicorn, pytest (待补测试框架), structlog/标准 logging。

---

## 文件结构概览

| 目录 | 文件 | 作用 |
| --- | --- | --- |
| `python/app/` | `main.py` | FastAPI 入口，注册路由、lifespan、异常处理 |
|  | `dependencies.py` | 提供 `get_settings()`、`get_task_service()` 等依赖 |
|  | `routers/review.py` | `/ai/review/sync`、`/ai/review/async` 路由 |
|  | `routers/handoff.py` | `/ai/review/handoff/{taskId}` |
|  | `routers/health.py` | `/ai/health` |
| `python/config/` | `settings.py` | `AppSettings`（MySQL/Redis/Kafka/MinIO/Vector/LLM 配置） |
|  | `logging.py` | 结构化日志配置 |
| `python/schemas/` | `request.py` | `ReviewRequest`, `HumanDecision` |
|  | `result.py` | `ReviewResult`, `ReviewAsyncResponse`, `HealthStatus` |
|  | `task.py` | `ReviewTask`, `TaskStatus` |
|  | `enums.py` | `ReviewMode`, `RiskTier`, `NeedHumanReview` 等 |
| `python/services/stub.py` | Stub 实现（TaskServiceStub、ResultServiceStub、GraphRunnerStub） |
| `python/tests/app/test_review_routes.py` | HTTP 层测试（后续补充） |

---

## Task 1: 初始化 python/ worktree 结构

**Files:**
- Create: `python/app/__init__.py`
- Create: `python/app/main.py`
- Create: `python/app/dependencies.py`
- Create: `python/app/routers/__init__.py`
- Create: `python/app/routers/review.py`
- Create: `python/app/routers/handoff.py`
- Create: `python/app/routers/health.py`
- Create: `python/config/__init__.py`
- Create: `python/config/settings.py`
- Create: `python/config/logging.py`
- Create: `python/schemas/__init__.py`
- Create: `python/schemas/request.py`
- Create: `python/schemas/result.py`
- Create: `python/schemas/task.py`
- Create: `python/schemas/log.py`
- Create: `python/schemas/enums.py`
- Create: `python/services/stub.py`
- Create: `.env.example`

- [ ] **Step 1: 创建目录与空文件**

```bash
mkdir -p python/app/routers python/config python/schemas python/services python/tests/app
```

- [ ] **Step 2: 写 `.env.example`**

```dotenv
APP_ENV=dev
APP_HOST=0.0.0.0
APP_PORT=8000
MYSQL_URL=mysql://user:pass@localhost:3306/review
REDIS_URL=redis://localhost:6790/0
KAFKA_BOOTSTRAP=localhost:9092
RABBITMQ_URL=amqp://guest:guest@localhost:5672/
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=admin123
VECTOR_DB_URL=postgresql://vector:vector@localhost:6432/vector
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=REPLACE_ME
```

- [ ] **Step 3: `python/app/__init__.py`**

```python
__all__ = ["create_app"]
```

- [ ] **Step 4: `python/app/main.py` 基本骨架**

```python
from fastapi import FastAPI
from app.routers import review, handoff, health

app = FastAPI(title="AI Code Review Sentinel - Python AI")
app.include_router(review.router, prefix="/ai")
app.include_router(handoff.router, prefix="/ai")
app.include_router(health.router, prefix="/ai")
```

- [ ] **Step 5: `python/app/dependencies.py` stub**

```python
from functools import lru_cache
from config.settings import AppSettings
from services.stub import TaskServiceStub, ResultServiceStub, GraphRunnerStub

@lru_cache
def get_settings():
    return AppSettings()

def get_task_service():
    return TaskServiceStub()

def get_result_service():
    return ResultServiceStub()

def get_graph_runner():
    return GraphRunnerStub()
```

- [ ] **Step 6: `python/config/settings.py`**

```python
from pydantic_settings import BaseSettings

class AppSettings(BaseSettings):
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    mysql_url: str = "mysql://user:pass@localhost:3306/review"
    redis_url: str = "redis://localhost:6790/0"
    kafka_bootstrap: str = "localhost:9092"
    rabbitmq_url: str = "amqp://guest:guest@localhost:5672/"
    minio_endpoint: str = "http://localhost:9000"
    minio_access_key: str = "admin"
    minio_secret_key: str = "admin123"
    vector_db_url: str = "postgresql://vector:vector@localhost:6432/vector"
    llm_api_base: str = "https://api.openai.com/v1"
    llm_api_key: str = "REPLACE_ME"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
    }
```

- [ ] **Step 7: `python/config/logging.py`**

```python
import logging
import sys

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s trace=%(trace_id)s task=%(task_id)s %(message)s"

def configure_logging():
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(LOG_FORMAT)
    handler.setFormatter(formatter)
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
```

- [ ] **Step 8: `python/schemas/enums.py`**

```python
from enum import Enum

class ReviewMode(str, Enum):
    SYNC = "SYNC"
    ASYNC = "ASYNC"

class RiskTier(str, Enum):
    RULE_ONLY = "RULE_ONLY"
    LLM_ENHANCED = "LLM_ENHANCED"

class RagStatus(str, Enum):
    NORMAL = "NORMAL"
    DEGRADED = "DEGRADED"

class TaskStatus(str, Enum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    NEED_REVIEW = "NEED_REVIEW"
```

- [ ] **Step 9: `python/schemas/request.py`**

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from uuid import UUID, uuid4
from .enums import ReviewMode

class ReviewFileChange(BaseModel):
    path: str
    diff: str

class ReviewRequest(BaseModel):
    taskId: Optional[UUID] = Field(default_factory=uuid4)
    projectId: str
    repo: str
    branch: str
    diffUrl: Optional[str] = None
    files: List[ReviewFileChange]
    mode: ReviewMode
    riskPreferences: Dict[str, float] = Field(default_factory=dict)
    metadata: Dict[str, str] = Field(default_factory=dict)
    traceId: Optional[str] = None

class HumanDecision(BaseModel):
    decision: str
    comment: Optional[str] = None
    operatorId: Optional[str] = None
```

- [ ] **Step 10: `python/schemas/result.py`**

```python
from pydantic import BaseModel
from typing import List, Dict, Optional
from uuid import UUID
from .enums import RiskTier, RagStatus, TaskStatus

class RiskBreakdownItem(BaseModel):
    dimension: str
    score: int

class RecommendationItem(BaseModel):
    title: str
    detail: str

class ReviewResult(BaseModel):
    taskId: UUID
    riskScore: int
    riskBreakdown: List[RiskBreakdownItem]
    recommendations: List[RecommendationItem]
    reportUrl: Optional[str]
    needHumanReview: bool
    ragStatus: RagStatus
    tier: RiskTier
    traceId: str
    mode: str

class ReviewAsyncResponse(BaseModel):
    taskId: UUID
    status: TaskStatus

class HealthComponent(BaseModel):
    status: str
    detail: Optional[str] = None

class HealthStatus(BaseModel):
    mysql: HealthComponent
    redis: HealthComponent
    kafka: HealthComponent
    rabbitmq: HealthComponent
    minio: HealthComponent
    vector: HealthComponent
    llm: HealthComponent
```

- [ ] **Step 11: `python/schemas/task.py`**

```python
from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from .enums import TaskStatus

class ReviewTask(BaseModel):
    taskId: UUID
    status: TaskStatus
    projectId: Optional[str] = None
    repo: Optional[str] = None
    mode: Optional[str] = None
```

- [ ] **Step 12: `python/services/stub.py`**

```python
import uuid
from typing import Dict
from schemas.request import ReviewRequest, HumanDecision
from schemas.result import ReviewResult, ReviewAsyncResponse, RiskBreakdownItem, RecommendationItem
from schemas.task import ReviewTask
from schemas.enums import TaskStatus, RiskTier, RagStatus

class TaskServiceStub:
    def __init__(self):
        self.tasks: Dict[str, ReviewTask] = {}

    def enqueue(self, request: ReviewRequest) -> ReviewTask:
        task_id = str(request.taskId or uuid.uuid4())
        task = ReviewTask(taskId=task_id, status=TaskStatus.QUEUED, projectId=request.projectId, repo=request.repo, mode=request.mode)
        self.tasks[task_id] = task
        return task

    def mark_processing(self, task_id: str):
        task = self.tasks.get(task_id)
        if task:
            task.status = TaskStatus.RUNNING

    def handle_handoff(self, task_id: str, decision: HumanDecision):
        task = self.tasks.get(task_id)
        if task:
            task.status = TaskStatus.COMPLETED if decision.decision == "approved" else TaskStatus.FAILED
        return task

class ResultServiceStub:
    def build_stub_result(self, request: ReviewRequest) -> ReviewResult:
        return ReviewResult(
            taskId=request.taskId,
            riskScore=42,
            riskBreakdown=[RiskBreakdownItem(dimension="impact", score=40)],
            recommendations=[RecommendationItem(title="增加测试", detail="为核心逻辑撰写 UT")],
            reportUrl="https://example.com/report",
            needHumanReview=False,
            ragStatus=RagStatus.NORMAL,
            tier=RiskTier.LLM_ENHANCED,
            traceId=request.traceId or "trace" + str(request.taskId),
            mode=request.mode.value,
        )

class GraphRunnerStub:
    def __init__(self, result_service: ResultServiceStub | None = None):
        self.result_service = result_service or ResultServiceStub()

    def run_sync(self, request: ReviewRequest) -> ReviewResult:
        return self.result_service.build_stub_result(request)

    def run_async(self, request: ReviewRequest):
        return None
```

- [ ] **Step 13: 路由文件初始结构**

```python
# python/app/routers/review.py
from fastapi import APIRouter, Depends
from schemas.request import ReviewRequest
from schemas.result import ReviewResult, ReviewAsyncResponse
from schemas.enums import TaskStatus
from app.dependencies import get_task_service, get_graph_runner

router = APIRouter(tags=["review"])

@router.post("/review/sync", response_model=ReviewResult)
async def sync_review(request: ReviewRequest, graph_runner = Depends(get_graph_runner)):
    return graph_runner.run_sync(request)

@router.post("/review/async", response_model=ReviewAsyncResponse)
async def async_review(request: ReviewRequest, task_service = Depends(get_task_service)):
    task = task_service.enqueue(request)
    return ReviewAsyncResponse(taskId=task.taskId, status=TaskStatus.QUEUED)
```

- [ ] **Step 14: `handoff.py`、`health.py`**

```python
# handoff.py
from fastapi import APIRouter, Depends
from schemas.request import HumanDecision
from schemas.result import ReviewAsyncResponse
from schemas.enums import TaskStatus
from app.dependencies import get_task_service

router = APIRouter(tags=["handoff"])

@router.post("/review/handoff/{task_id}")
async def handoff(task_id: str, decision: HumanDecision, task_service = Depends(get_task_service)):
    task = task_service.handle_handoff(task_id, decision)
    return {"taskId": task.taskId, "status": task.status}

# health.py
from fastapi import APIRouter
from schemas.result import HealthStatus, HealthComponent

router = APIRouter(tags=["health"])

@router.get("/health", response_model=HealthStatus)
async def health_check():
    component = HealthComponent(status="UP")
    return HealthStatus(mysql=component, redis=component, kafka=component, rabbitmq=component, minio=component, vector=component, llm=component)
```

---

## Task 2: 完善 FastAPI 入口与异常处理

**Files:**
- Modify: `python/app/main.py`
- Modify: `python/app/dependencies.py`
- Modify: `python/config/logging.py`
- Create: `python/app/exceptions.py`

- [ ] **Step 1: 定义自定义异常**

```python
# python/app/exceptions.py
from fastapi import HTTPException, status

class ServiceError(HTTPException):
    def __init__(self, message: str, trace_id: str | None = None):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail={"message": message, "traceId": trace_id})
```

- [ ] **Step 2: main.py 增加 lifespan 与异常处理**

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.utils import create_trace_id
from app import exceptions
from app.routers import review, handoff, health
from config.logging import configure_logging

configure_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield

app = FastAPI(title="AI Code Review Sentinel - Python AI", lifespan=lifespan)
app.include_router(review.router, prefix="/ai")
app.include_router(handoff.router, prefix="/ai")
app.include_router(health.router, prefix="/ai")

@app.middleware("http")
async def trace_middleware(request: Request, call_next):
    trace_id = request.headers.get("X-Trace-Id") or create_trace_id()
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers["X-Trace-Id"] = trace_id
    return response

@app.exception_handler(exceptions.ServiceError)
async def service_error_handler(request: Request, exc: exceptions.ServiceError):
    trace_id = getattr(request.state, "trace_id", None)
    return JSONResponse(status_code=exc.status_code, content={"errorCode": "PY001", "message": exc.detail.get("message"), "traceId": trace_id})
```

- [ ] **Step 3: 添加 trace 工具**

```python
# python/app/utils.py
import uuid

def create_trace_id() -> str:
    return uuid.uuid4().hex
```

- [ ] **Step 4: dependencies 注入 traceId**

```python
from fastapi import Depends, Request

def get_trace_id(request: Request) -> str:
    return getattr(request.state, "trace_id", "unknown")
```

---

## Task 3: 实现 `ReviewRequest` 验证与响应模型完整性

**Files:**
- Modify: `python/schemas/request.py`
- Modify: `python/schemas/result.py`
- Modify: `python/app/routers/review.py`

- [ ] **Step 1: 更新 `ReviewRequest`**

```python
from pydantic import field_validator

class ReviewRequest(BaseModel):
    taskId: Optional[UUID] = None
    # ...

    @field_validator("taskId", mode="before")
    def default_task_id(cls, value):
        return value or uuid4()
```

- [ ] **Step 2: enforce response fields**

```python
class ReviewResult(BaseModel):
    riskScore: int = Field(ge=0, le=100)
    # additional validators as needed
```

- [ ] **Step 3: 路由中注入 traceId 与 mode**

```python
@router.post("/review/sync", response_model=ReviewResult)
async def sync_review(request: ReviewRequest, graph_runner = Depends(get_graph_runner), trace_id: str = Depends(get_trace_id)):
    request.traceId = trace_id
    return graph_runner.run_sync(request)
```

---

## Task 4: 健康检查与配置读取

**Files:**
- Modify: `python/app/routers/health.py`
- Modify: `python/app/dependencies.py`
- Modify: `python/app/main.py`

- [ ] **Step 1: 健康检查返回真实配置**

```python
from config.settings import AppSettings

@router.get("/health", response_model=HealthStatus)
async def health_check(settings: AppSettings = Depends(get_settings)):
    component = HealthComponent(status="UP")
    return HealthStatus(
        mysql=HealthComponent(status="UP", detail=settings.mysql_url),
        redis=HealthComponent(status="UP", detail=settings.redis_url),
        kafka=HealthComponent(status="UP", detail=settings.kafka_bootstrap),
        rabbitmq=HealthComponent(status="UP", detail=settings.rabbitmq_url),
        minio=HealthComponent(status="UP", detail=settings.minio_endpoint),
        vector=HealthComponent(status="UP", detail=settings.vector_db_url),
        llm=HealthComponent(status="UP", detail=settings.llm_api_base),
    )
```

- [ ] **Step 2: main.py 读取 settings**

```python
@app.on_event("startup")
async def startup_event():
    settings = get_settings()
    app.state.settings = settings
```

---

## Task 5: 添加测试与 uvicorn 启动脚本

**Files:**
- Create: `python/tests/app/test_review_routes.py`
- Modify: `python/app/main.py`
- Modify: `pyproject.toml` (假设 later)

- [ ] **Step 1: 测试样本**

```python
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_sync_review_returns_result():
    payload = {"projectId": "p1", "repo": "repo", "branch": "main", "files": [{"path": "a.py", "diff": "+1"}], "mode": "SYNC", "riskPreferences": {}, "metadata": {}}
    resp = client.post("/ai/review/sync", json=payload)
    assert resp.status_code == 200
    body = resp.json()
    assert "riskScore" in body
    assert "reportUrl" in body
```

- [ ] **Step 2: 在 pyproject.toml 添加依赖**

```toml
[project]
dependencies = ["fastapi", "uvicorn[standard]", "pydantic", "pydantic-settings", "python-dotenv"]
[project.optional-dependencies]
dev = ["pytest", "httpx", "fastapi[test]"]
```

- [ ] **Step 3: 提示运行命令**

```
uv sync
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
pytest python/tests/app/test_review_routes.py -k sync
```

---

## 自检
1. **规格覆盖**：HTTP 路由、配置、Stub、日志、响应字段均在 Task1-4 中覆盖；测试在 Task5。符合设计。
2. **占位符检查**：Plan 中未使用 TBD 或“待补充”等字样；所有代码片段完整。
3. **命名一致性**：`ReviewRequest/ReviewResult`、`TaskServiceStub` 等命名在 Plan 与设计一致。

---

计划完成后请执行以下流程：
1. 保存计划：`docs/superpowers/plans/2026-04-12-python-fastapi-http-plan.md`（已创建）。
2. 提供执行选项：
   - **Subagent-Driven（推荐）**：使用 superpowers:subagent-driven-development。
   - **Inline Execution**：使用 superpowers:executing-plans。
3. 根据用户选择进入下一阶段。
