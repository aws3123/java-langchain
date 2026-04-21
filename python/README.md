# Python AI 层

## 快速开始

```bash
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
uv run python tools/run_graph.py --task demo
uv run python mq/consumer.py --interval 1.0
# 指定后端（默认 inmemory）
MQ_BACKEND=inmemory uv run python mq/consumer.py --interval 1.0
MQ_BACKEND=kafka uv run python mq/consumer.py --interval 1.0
MQ_BACKEND=rabbitmq uv run python mq/consumer.py --interval 1.0
```

## API 路径
- `POST /ai/review/sync`
- `POST /ai/review/async`
- `GET /ai/review/tasks/{taskId}`
- `GET /ai/review/logs/{taskId}`
- `GET /ai/review/handoff/{taskId}`
- `POST /ai/review/handoff/{taskId}`
- `GET /ai/health`

## LangGraph 节点流水线
依赖注入在 `app/dependencies.py` 中通过 `GraphBuilder` 按固定顺序组装：
1. `diff` → `analyze_diff`
2. `classifier` → `classify_changes`
3. `rules` → `run_rule_checks`
4. `rag` → `run_rag`
5. `scoring` → `score_risks`
6. `report` → `summarize`

每个节点执行都会通过 `LogService` 写入 `NodeLog`，并由 telemetry hook 记录成功/失败事件。

## Stage B 消息后端（可切换）
- `MQ_BACKEND=inmemory`：本地开发/测试使用内存队列。
- `MQ_BACKEND=kafka`：使用 Kafka producer/consumer。
- `MQ_BACKEND=rabbitmq`：使用 RabbitMQ producer/consumer。

`/ai/review/async` 路由入口保持不变，仍通过 `producer.send(...)` 入队。

## Stage C 数据访问（默认真实后端）
- 默认使用真实后端：MySQL（任务/结果/日志）、Redis（任务状态缓存）、MinIO（报告对象）、pgvector（事故检索）。
- 如需回退本地模拟，可显式设置 `PERSISTENCE_BACKEND=inmemory`。
- 向量检索默认 `VECTOR_BACKEND=pgvector`。
- 语义检索使用 embedding：`EMBEDDING_MODEL`（默认 `text-embedding-3-small`）、`EMBEDDING_TIMEOUT_SECONDS`（默认 `10`）。

## Stage E 状态语义（异步闭环 + 人工复核）
- `TaskStatus.SUCCEEDED`：流程完成，无需人工介入。
- `TaskStatus.NEED_REVIEW`：风险触发人工复核，需调用 handoff 决策接口。
- `TaskStatus.FAILED`：执行失败或人工驳回。

### Handoff POST 请求体示例
```json
{
  "decision": "APPROVED",
  "operator": "alice",
  "comment": "checked and approved"
}
```

- `decision=APPROVED` -> 任务转为 `SUCCEEDED`
- `decision=REJECTED|CHANGES_REQUESTED` -> 任务转为 `FAILED`
- 非 `NEED_REVIEW` 状态提交决策会返回 `409`

## 工具清单（typed ToolRegistry）
默认注册位于 `tools/registry.py::build_default_registry()`：
- `diff_analyzer`
- `sql_risk_checker`
- `api_breaking_checker`
- `incident_search`
- `test_coverage_checker`
- `config_change_checker`

## 部署（Stage C + E）
```bash
# 构建并启动（默认 inmemory）
docker compose -f docker-compose.yml up --build

# 切换后端示例
MQ_BACKEND=kafka docker compose -f docker-compose.yml up --build
MQ_BACKEND=rabbitmq docker compose -f docker-compose.yml up --build
```

## 健康检查语义（P0-3）
- `GET /ai/health` 执行真实依赖探测：`mysql/redis/kafka/rabbitmq/minio/vector/llm`
- 返回体包含 `overall` 与各组件状态：`UP | DOWN | SKIPPED`
- 任一必检依赖失败时返回 `503`
- 当 `MQ_BACKEND=inmemory` 时，`kafka` 与 `rabbitmq` 返回 `SKIPPED`，不影响 `overall`

## 推荐测试命令
```bash
uv run pytest tests/app/test_health_route.py -q
uv run pytest tests/app -q
uv run pytest tests/repositories/test_sql_repositories.py tests/services/test_stage_c_result_storage.py tests/tools/test_incident_search_pgvector.py -q
uv run pytest tests/mq/test_bus.py tests/mq/test_producer.py tests/mq/test_consumer.py -q
uv run pytest tests/telemetry/test_logging_hook.py -q
uv run pytest tests/graph/test_nodes.py tests/graph/test_runner.py tests/graph/test_pipeline.py -q
uv run pytest tests/tools/test_registry.py tests/services/test_log_service.py -q
uv run pytest tests/app/test_review_routes.py -q
uv run pytest tests/integration/test_repo_wiring.py -q
```
