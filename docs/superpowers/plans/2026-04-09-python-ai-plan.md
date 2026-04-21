# Python AI Layer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the FastAPI + LangGraph Python service that powers AI Code Review Sentinel's AI layer, including HTTP/MQ entrypoints, LangGraph workflow, tools, report generation, vector/MQ abstractions, and Human-in-the-loop.

**Architecture:** Single FastAPI app handles synchronous HTTP calls and orchestrates MQ consumer for async jobs. A modular service layer (task/result/report/vector/object storage) feeds a LangGraph pipeline (Diff→HumanGate). Tool registry abstracts risk tools. Kafka/RabbitMQ and Milvus/pgvector/Qdrant adaptors share interfaces. Redis manages idempotency and HumanGate state. Report generation uses Jinja2 templates stored in MinIO.

**Tech Stack:** Python 3.11, FastAPI, uvicorn, SQLAlchemy (MySQL), Redis (redis-py), LangChain/LangGraph, kafka-python, aio-pika, MinIO SDK, Pydantic, Jinja2, pytest, uv.

---

### Task 1: Project scaffolding & dependencies

**Files:**
- Create: `python/pyproject.toml`, `python/uv.lock`, `python/.env.example`, `python/README.md`, `python/Makefile`
- Create directories: `python/app`, `python/config`, `python/schemas`, `python/repositories`, `python/services`, `python/mq`, `python/graph`, `python/graph/nodes`, `python/tools`, `python/telemetry`, `python/tests`, `python/scripts`

- [ ] **Step 1: Write `pyproject.toml`**

```toml
[project]
name = "ai-code-review-sentinel"
version = "0.1.0"
description = "Python AI layer for AI Code Review Sentinel"
requires-python = ">=3.11"
readme = "README.md"

[project.dependencies]
fastapi = "^0.110.0"
uvicorn = "^0.29.0"
pydantic = "^2.6.0"
langchain = "^0.1.0"
langgraph = "^0.0.30"
sqlalchemy = "^2.0.28"
aiosqlite = "^0.20.0"
mysqlclient = "^2.2.4"
redis = "^5.0.1"
httpx = "^0.27.0"
kafka-python = "^2.0.2"
aio-pika = "^9.4.2"
minio = "^7.2.5"
jinja2 = "^3.1.3"
pymilvus = "^2.4.0"
pgvector = "^0.2.5"
qdrant-client = "^1.7.0"
python-dotenv = "^1.0.1"
structlog = "^24.1.0"

[project.optional-dependencies]
test = ["pytest", "pytest-asyncio", "httpx[client]", "faker", "testcontainers"]

[tool.uv]
dev-dependencies = ["black", "ruff", "mypy"]
```

- [ ] **Step 2: Create `.env.example`** listing MYSQL/REDIS/MQ/MINIO/LLM/VECTOR configs.

```env
APP_PORT=8000
DB_URL=mysql+mysqlclient://user:pass@localhost:3306/review
REDIS_URL=redis://localhost:6379/0
KAFKA_BROKERS=localhost:9092
RABBITMQ_URL=amqp://guest:guest@localhost:5672/
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minio
MINIO_SECRET_KEY=minio123
MINIO_BUCKET=review-reports
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=changeme
VECTOR_PROVIDER=milvus
MILVUS_URI=http://localhost:19530
PGVECTOR_DSN=postgresql://...
QDRANT_URL=http://localhost:6333
```

- [ ] **Step 3: README.md** with commands (`uv sync`, `uv run uvicorn app.main:app --reload`, `pytest`).

- [ ] **Step 4: Makefile**

```makefile
.PHONY: install dev server consumer test format lint
install:
	uv sync

dev:
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port $$APP_PORT

consumer:
	uv run python mq/consumer.py

test:
	uv run pytest

format:
	uv run black .

lint:
	uv run ruff check .
```

- [ ] **Step 5: Run `uv sync`**

Command: `cd python && uv sync`
Expected: Resolves dependencies, creates `.venv`.

### Task 2: Settings, dependency wiring, FastAPI app

**Files:**
- Create: `python/config/settings.py`, `python/app/dependencies.py`, `python/app/main.py`, `python/app/routers/review.py`, `python/app/routers/health.py`, `python/app/routers/handoff.py`

- [ ] **Step 1: Implement `Settings`**

```python
# python/config/settings.py
from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    app_port: int = 8000
    db_url: str
    redis_url: str
    kafka_brokers: str
    rabbitmq_url: str
    minio_endpoint: str
    minio_access_key: str
    minio_secret_key: str
    minio_bucket: str
    llm_api_base: str
    llm_api_key: str
    vector_provider: str = "milvus"
    milvus_uri: str | None = None
    pgvector_dsn: str | None = None
    qdrant_url: str | None = None
    class Config:
        env_file = ".env"
settings = Settings()
```

- [ ] **Step 2: Dependency module** registers SQLAlchemy engine, Redis client, Settings.

```python
# python/app/dependencies.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import redis
from config.settings import settings
engine = create_engine(settings.db_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)
redis_client = redis.Redis.from_url(settings.redis_url, decode_responses=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_redis():
    return redis_client

def get_settings():
    return settings
```

- [ ] **Step 3: FastAPI app factory**

```python
# python/app/main.py
from fastapi import FastAPI
from app.routers import review, health, handoff
app = FastAPI(title="AI Code Review Sentinel AI Layer")
app.include_router(review.router, prefix="/ai/review", tags=["review"])
app.include_router(health.router, prefix="/ai", tags=["health"])
app.include_router(handoff.router, prefix="/ai/review", tags=["handoff"])
```

- [ ] **Step 4: Health router**

```python
# python/app/routers/health.py
from fastapi import APIRouter
router = APIRouter()
@router.get("/health")
def health():
    return {"status": "ok"}
```

- [ ] **Step 5: Run `uv run uvicorn app.main:app --reload`**

Expected: Starts server, `/ai/health` returns `{"status":"ok"}`.

### Task 3: Schemas & enums

**Files:** `python/schemas/enums.py`, `python/schemas/request.py`, `python/schemas/result.py`, `python/schemas/task.py`, `python/schemas/log.py`

- [ ] **Step 1: Enums**

```python
from enum import Enum
class ReviewMode(str, Enum):
    SYNC = "SYNC"
    ASYNC = "ASYNC"
class TaskStatus(str, Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    NEED_REVIEW = "NEED_REVIEW"
class Tier(str, Enum):
    FULL = "FULL"
    RULE_ONLY = "RULE_ONLY"
class RAGStatus(str, Enum):
    NORMAL = "NORMAL"
    DEGRADED = "DEGRADED"
```

- [ ] **Step 2: Review request schema**

```python
from pydantic import BaseModel, Field
from .enums import ReviewMode
class ReviewRequest(BaseModel):
    task_id: str | None = Field(default=None, alias="taskId")
    project_id: str = Field(alias="projectId")
    repo: str
    branch: str
    diff: str
    mode: ReviewMode
    risk_preferences: dict[str, float] | None = Field(default=None, alias="riskPreferences")
    metadata: dict[str, str] | None = None
    trace_id: str | None = Field(default=None, alias="traceId")
```

- [ ] **Step 3: Result schema**

```python
from typing import List
from .enums import TaskStatus, Tier, RAGStatus
class RiskBreakdown(BaseModel):
    dimension: str
    score: float
    explanation: str
class ReviewResult(BaseModel):
    task_id: str = Field(alias="taskId")
    status: TaskStatus
    risk_score: float = Field(alias="riskScore")
    risk_breakdown: List[RiskBreakdown] = Field(default_factory=list, alias="riskBreakdown")
    recommendations: List[str] = []
    report_url: str | None = Field(default=None, alias="reportUrl")
    need_human_review: bool = Field(alias="needHumanReview", default=False)
    rag_status: RAGStatus = Field(default=RAGStatus.NORMAL, alias="ragStatus")
    tier: Tier = Tier.FULL
    trace_id: str | None = Field(default=None, alias="traceId")
```

- [ ] **Step 4: Task & log schemas**

```python
class ReviewTask(BaseModel):
    id: str
    project_id: str
    status: TaskStatus
    payload: dict
    mode: ReviewMode
    retry_count: int = 0
    trace_id: str

class NodeLog(BaseModel):
    task_id: str
    node: str
    input: dict
    output: dict
    duration_ms: int
    status: str
    timestamp: datetime
```

- [ ] **Step 5: Add FastAPI response models** in routers using these schemas.

### Task 4: Repository layer

**Files:** `python/repositories/base.py`, `python/repositories/task_repository.py`, `python/repositories/result_repository.py`, `python/repositories/log_repository.py`

- [ ] **Step 1: SQLAlchemy base**

```python
# python/repositories/base.py
from sqlalchemy.orm import declarative_base
Base = declarative_base()
```

- [ ] **Step 2: ORM models**

```python
# python/repositories/task_repository.py
from sqlalchemy import Column, String, Text, Integer, Enum
from .base import Base
from schemas.enums import TaskStatus, ReviewMode
class ReviewTaskModel(Base):
    __tablename__ = "review_task"
    id = Column(String(64), primary_key=True)
    project_id = Column(String(64))
    repo = Column(String(256))
    branch = Column(String(128))
    payload = Column(Text)
    status = Column(Enum(TaskStatus))
    mode = Column(Enum(ReviewMode))
    retry_count = Column(Integer, default=0)
    trace_id = Column(String(64))
```

- [ ] **Step 3: Repository methods**

```python
class TaskRepository:
    def __init__(self, session):
        self.session = session
    def create(self, task: ReviewTaskModel):
        self.session.add(task)
        self.session.commit()
    def update_status(self, task_id: str, status: TaskStatus):
        task = self.session.get(ReviewTaskModel, task_id)
        task.status = status
        self.session.commit()
```

- [ ] **Step 4: Result repository** storing risk fields & report.

- [ ] **Step 5: Log repository** for Node/Tool logs.

### Task 5: Service layer (Task/Result/Report)

**Files:** `python/services/task_service.py`, `python/services/result_service.py`, `python/services/report_service.py`

- [ ] **TaskService** handles enqueue, status transitions, Redis idempotency.

```python
class TaskService:
    def __init__(self, repo: TaskRepository, redis_client):
        self.repo = repo
        self.redis = redis_client
    def enqueue(self, request: ReviewRequest, trace_id: str) -> str:
        task_id = request.task_id or str(uuid.uuid4())
        model = ReviewTaskModel(...)
        self.repo.create(model)
        self.redis.set(f"review:task:{task_id}", "QUEUED", ex=3600)
        return task_id
    def mark_processing(self, task_id: str):
        self.repo.update_status(task_id, TaskStatus.PROCESSING)
        self.redis.set(f"review:task:{task_id}", "PROCESSING", ex=3600)
```

- [ ] **ResultService** persists ReviewResult, publishes result events via broker, updates Redis.

```python
class ResultService:
    def __init__(self, repo: ResultRepository, redis_client, broker: MessageBroker):
        ...
    def persist_sync(self, result: ReviewResult):
        self.repo.upsert(result)
        self.redis.set(f"review:task:{result.task_id}", result.status.value, ex=3600)
```

- [ ] **ReportService**

```python
from jinja2 import Environment, FileSystemLoader
class ReportService:
    def __init__(self, object_storage: ObjectStorageClient):
        self.env = Environment(loader=FileSystemLoader("templates"))
        self.storage = object_storage
    def generate(self, summary: dict) -> str:
        mkd = self.env.get_template("report.md.j2").render(**summary)
        html = markdown2.markdown(mkd)
        return self.storage.upload_report(..., html)
```

### Task 6: Vector store & object storage abstractions

**Files:** `python/services/vector_store.py`, `python/services/object_storage.py`

- [ ] Define `VectorStoreClient` interface + Milvus/Pgvector/Qdrant classes.

```python
class VectorStoreClient(ABC):
    @abstractmethod
    def query(self, text: str, top_k: int, filters: dict | None = None) -> list[dict]:
        ...
```

- [ ] Object storage client using MinIO.

```python
from minio import Minio
class MinioClient(ObjectStorageClient):
    def __init__(self, settings: Settings):
        self.client = Minio(settings.minio_endpoint, settings.minio_access_key, settings.minio_secret_key, secure=False)
    def upload_report(self, project: str, task_id: str, html: str) -> str:
        path = f"reports/{project}/{task_id}.html"
        data = html.encode()
        self.client.put_object(settings.minio_bucket, path, io.BytesIO(data), len(data), content_type="text/html")
        return self.client.presigned_get_object(settings.minio_bucket, path, expires=timedelta(days=7))
```

### Task 7: Message broker abstraction & adapters

**Files:** `python/mq/broker.py`, `python/mq/kafka_adapter.py`, `python/mq/rabbitmq_adapter.py`, `python/mq/consumer.py`

- [ ] Broker interface.

```python
class MessageBroker(Protocol):
    def publish(self, topic: str, payload: dict, headers: dict | None = None) -> None: ...
    def consume(self, topic: str, handler: Callable[[dict], None]): ...
```

- [ ] Kafka adapter using kafka-python `KafkaProducer`/`KafkaConsumer`.

- [ ] RabbitMQ adapter using aio-pika.

- [ ] Consumer entrypoint `consumer.py` selects broker via settings, subscribes to `review.task.created`.

### Task 8: Tool framework & implementations

**Files:** `python/tools/base.py`, `python/tools/registry.py`, `python/tools/*.py`

- [ ] Base Tool protocol + context object.

```python
class ToolContext(BaseModel):
    trace_id: str
    project_id: str

class Tool(Protocol):
    name: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    async def run(self, input: BaseModel, context: ToolContext) -> BaseModel:
        ...
```

- [ ] Implement placeholder logic for six tools (diff analyzer, SQL risk, API breaking, incident search, test coverage, config change) returning structured outputs.

- [ ] Registry handles logging.

```python
class ToolRegistry:
    def __init__(self, tools: dict[str, Tool], telemetry: TelemetryService):
        self.tools = tools
        self.telemetry = telemetry
    async def run(self, name: str, input_data: dict, context: ToolContext):
        tool = self.tools[name]
        input_obj = tool.input_model(**input_data)
        start = time.perf_counter()
        output = await tool.run(input_obj, context)
        duration = (time.perf_counter() - start) * 1000
        self.telemetry.log_tool_call(name, duration, context.trace_id)
        return output
```

### Task 9: LangGraph nodes & runner

**Files:** `python/graph/runner.py`, `python/graph/builder.py`, `python/graph/nodes/*.py`

- [ ] Define Pydantic IO models per node.

```python
# python/graph/nodes/diff_parse.py
class DiffParseInput(BaseModel):
    diff: str
class DiffParseOutput(BaseModel):
    files: list[ParsedFile]
```

- [ ] Implement each node referencing services/tools defined earlier.
- [ ] `builder.py` wires nodes.

```python
from langgraph.graph import StateGraph

def build_graph(services, tools):
    graph = StateGraph()
    graph.add_node("diff_parse", DiffParseNode(services.task_service))
    ...
    return graph.compile()
```

- [ ] `runner.py` exposes `run_sync(request)` and `run_async(task_payload)`.

```python
class LangGraphRunner:
    def __init__(self, builder, telemetry):
        self.graph = builder()
        self.telemetry = telemetry
    def run_sync(self, payload):
        state = self.graph.invoke(payload)
        return state["result"]
```

### Task 10: HTTP handlers & MQ flow wiring

**Files:** `python/app/routers/review.py`, `python/app/routers/handoff.py`, updates to services

- [ ] Implement `POST /ai/review/sync`

```python
@router.post("/sync", response_model=ReviewResult)
async def sync_review(request: ReviewRequest, task_service: TaskService = Depends(...), runner: LangGraphRunner = Depends(...)):
    trace_id = request.trace_id or str(uuid.uuid4())
    task_id = task_service.ensure_task(request, trace_id)
    result = await runner.run_sync({"taskId": task_id, ...})
    return result
```

- [ ] Implement `POST /ai/review/async`

- [ ] Implement `POST /ai/review/handoff/{taskId}` calling HumanGate resume.

### Task 11: Telemetry & logging

**Files:** `python/telemetry/metrics.py`, `python/telemetry/events.py`, integration into nodes/services.

- [ ] Provide wrappers `record_node_metrics`, `log_prompt`, `emit_event`.

```python
import structlog
logger = structlog.get_logger()
class TelemetryService:
    def record_node(self, task_id, node, duration, status):
        logger.info("node.finish", task_id=task_id, node=node, duration=duration, status=status)
```

### Task 12: Tests & scripts

**Files:** `python/tests/unit/test_task_service.py`, `python/tests/graph/test_pipeline.py`, `python/tests/integration/test_async_flow.py`, `python/scripts/mock_consumer.py`, `python/tools/run_graph.py`

- [ ] Write unit tests for TaskService, ResultService, ReportService (Mock repos/object storage).
- [ ] Write graph test verifying nodes produce expected outputs with stubbed tools.
- [ ] Integration test uses `pytest` + `asyncio` to simulate MQ message.
- [ ] `scripts/mock_consumer.py` to push sample payload onto broker.

### Task 13: Documentation updates

**Files:** `README.md`, `CLAUDE.md`, `docs/api-contract.md`

- [ ] Update top-level README to add Python module commands & architecture summary.
- [ ] Update CLAUDE.md with actual directories/commands once implemented.
- [ ] Create `docs/api-contract.md` summarizing DTO (ReviewRequest/Result) and status enums.

### Task 14: Verification & final checks

- [ ] Run `uv sync` (to ensure lock updated), `uv run pytest`.
- [ ] Start FastAPI server & consumer, send sample requests via `curl` or `httpx`, verify responses and report URLs.
- [ ] Check MinIO bucket for generated report.
- [ ] Ensure telemetry logs show node/tool entries and human gate markers.
- [ ] Prepare git commits per logical chunk.
