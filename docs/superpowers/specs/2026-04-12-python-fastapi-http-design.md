# Python FastAPI HTTP 层实现设计（2026-04-12）

## 1. 目标与范围
- 在 `python/` worktree 中搭建 FastAPI 服务骨架，包含 `main.py`、`dependencies.py`、`routers/review.py`、`routers/health.py`、`routers/handoff.py`。
- 实现 `/ai/review/sync`、`/ai/review/async`、`/ai/review/handoff/{taskId}`、`/ai/health` 四个路由，返回与 README / Python 设计规格一致的字段。
- 当前阶段使用 Stub Service/Graph 返回固定结果，但接口签名和响应结构需最终定稿，为后续 Service/Repository/LangGraph/MQ 实现奠定基础。
- 所有回复保持中文，连接信息通过配置文件预置（例如 Redis 监听 6790 端口），方便未来替换。

## 2. 目录结构与配置
```
python/
  app/
    __init__.py
    main.py
    dependencies.py
    routers/
      __init__.py
      review.py
      health.py
      handoff.py
  config/
    __init__.py
    settings.py
    logging.py
  schemas/
    __init__.py
    request.py
    result.py
    task.py
    log.py
    enums.py
```
- `config/settings.py`：使用 `pydantic-settings` 定义 `AppSettings`，包含 MySQL、Redis、Kafka/RabbitMQ、MinIO、向量库、LLM 等连接信息，默认端口按用户指定（例如 Redis 6790）。提供 `.env.example`。
- `config/logging.py`：配置结构化日志格式，确保 traceId、taskId 等字段输出。
- `app/dependencies.py`：加载 `AppSettings`，初始化 Stub Service（TaskServiceStub、ResultServiceStub、GraphRunnerStub），并通过 FastAPI `Depends` 注入。
- `schemas/` 定义所有请求/响应模型，确保与 README/设计文档字段一致。

## 3. HTTP 路由行为
1. `POST /ai/review/sync`
   - 请求：`schemas.request.ReviewRequest`
   - 流程：调用 `GraphRunnerStub.run_sync`，返回 `schemas.result.ReviewResult`，包含 `riskScore`、`riskBreakdown[]`、`recommendations[]`、`reportUrl`、`needHumanReview`、`ragStatus`、`tier`、`traceId`、`mode`。
   - 异常：若服务错误，返回降级数据（`tier="RULE_ONLY"`，`ragStatus="DEGRADED"`）。
2. `POST /ai/review/async`
   - 请求同上，若缺 `taskId` 则由 `TaskServiceStub` 生成 UUID。
   - 返回 `ReviewAsyncResponse`：`{"taskId": ..., "status": "QUEUED"}`，并在 Stub TaskService 内记录任务。
3. `POST /ai/review/handoff/{taskId}`
   - 请求：`HumanDecision`（`decision=approved|changes_requested|reject`，`comment`，`operatorId`）。
   - Stub 行为：记录决策并返回 `{ taskId, status: "RESUMED"|"COMPLETED" }`。
4. `GET /ai/health`
   - 返回 `{ "mysql": {"status": "UP"}, "redis": {"status": "UP"}, ... }`；Stub 阶段默认 `UP`，后续可根据依赖真实状态更新。

路由由 `app/main.py` 注册，统一加前缀 `/ai`，并使用 lifespan 初始化/关闭依赖。

## 4. Stub Service 与异常处理
- `TaskServiceStub`
  - 方法：`enqueue(request) -> ReviewTask`, `mark_processing(task_id)`, `handle_handoff(task_id, decision)`。
  - 使用 `dict` 模拟任务存储，后续替换为 MySQL/Redis 实现。
- `ResultServiceStub`
  - `build_stub_result(request)`：返回固定 `riskScore`、`riskBreakdown`、`recommendations`、`reportUrl`、`traceId` 等。
- `GraphRunnerStub`
  - `run_sync(payload)` 调用 `ResultServiceStub`，`run_async(payload)` 返回 `None`（占位）。

异常处理：
- 在 `app/main.py` 中注册统一的 `ServiceError`/`ValidationError` handler，返回 `{"errorCode":"PY001","message":"...","traceId":"..."}`。
- 若依赖初始化失败，`lifespan` 抛出异常阻止服务启动。
- HTTP 路由内部使用 `depends` 注入的服务，捕获异常后记录日志并返回合规响应。

## 5. 日志、追踪与扩展钩子
- 每个请求检查 Header `X-Trace-Id`，若缺失则生成 UUID，写入 `Request.state.trace_id`；日志包含 `traceId/taskId/route`。
- `config/logging.py` 采用 `structlog` 或标准 logging + JSON Formatter，预留对接 OpenTelemetry 的接口。
- `app/dependencies.py` 集中管理所有服务实例，未来接入真实实现（TaskService/ResultService/GraphRunner/LangGraph/MQ）时只需替换该文件。
- `schemas` 模型将被 Service、LangGraph、MQ 消费者共用，实现数据一致。

## 6. 下一步衔接
- 阶段 C（Service/Repository/数据访问）：在 `services/`、`repositories/` 中实现真实 MySQL/Redis/MinIO/向量库逻辑，替换 Stub。
- 阶段 D（LangGraph 节点与工具）：实现 `graph/`、`tools/` 目录及真实业务流程，`GraphRunnerStub` 替换为 LangGraph Runner。
- 阶段 B（MQ 消费者）：落地 `mq/` 目录，使用 settings 中的 Kafka/RabbitMQ 配置。
- 阶段 E（其他需求）：包括 Human-in-the-loop 完整流程、Telemetry、部署等。

---
该设计文件描述了 FastAPI HTTP 层的结构、路由、Stub 行为与扩展点，可立即用于后续 Plan/Implementation。