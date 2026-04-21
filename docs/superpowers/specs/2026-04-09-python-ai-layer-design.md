# Python AI 层整体架构设计（FastAPI + LangGraph）

## 1. 背景与目标
- 项目：AI Code Review Sentinel，双栈架构（Java 业务层 + Python AI 层）。
- 需求：在空仓库中率先落地 Python AI 层骨架，满足 README / CLAUDE / 多层计划中的同步 HTTP、异步 MQ、LangGraph 工作流、Tool 调用、报告生成、Human-in-the-loop 与观测要求。
- 范围：
  - FastAPI 服务（HTTP 接口 + 健康检查）。
  - MQ 消费者，适配 Kafka / RabbitMQ。
  - Service / Repository 层，负责 MySQL / Redis / MinIO / 向量库等依赖。
  - LangGraph 节点与 Runner，串联 Diff 解析到 Human Gate 的全链路。
  - Tool 抽象与日志记录。
  - 报告生成（Markdown & HTML），并存储到 MinIO。
  - Human-in-the-loop 流程（人工确认 API + 状态机）。
  - 可观测性（LangGraph 节点耗时、Tool 调用、降级标记）。
- 不在本轮内：具体 LLM Prompt 细节、外部工具的完整实现逻辑（可用占位/Mock，在 Tool 框架内扩展）。

## 2. 总体架构
```
FastAPI (HTTP) ─┬─> LangGraph Runner ──> 节点链路 ──> Report & HumanGate
                 │
                 └─> Message Broker (Kafka/RabbitMQ) Consumer ─> LangGraph Runner ...

Services/Repositories: Task/Result/Log/Report/VectorStore/ObjectStorage
External Dependencies: MySQL, Redis, Kafka/RabbitMQ, MinIO, Vector DB (Milvus/pgvector/Qdrant), LLM Provider
Telemetry: OpenTelemetry, structured logs
```
- FastAPI 提供 `/ai/review/sync`、`/ai/review/async`、`/ai/health`、`/ai/review/handoff/{taskId}`。
- LangGraph Runner 注入所有节点、工具、服务依赖，在同步和异步场景复用。
- Message Broker 通过接口抽象，Kafka/RabbitMQ 适配器可热切换。
- 服务层（TaskService / ResultService / ReportService / VectorStoreService 等）屏蔽数据访问细节，确保 LangGraph 节点专注业务逻辑。
- Telemetry 模块统一记录节点耗时、工具调用、降级事件，支持 OpenTelemetry 与自研事件总线。

## 3. 目录结构
```
python/
  app/
    __init__.py
    main.py
    dependencies.py
    routers/
      review.py
      health.py
      handoff.py
  config/
    settings.py
    logging.py
  schemas/
    request.py
    result.py
    task.py
    log.py
    enums.py
  repositories/
    base.py
    task_repository.py
    result_repository.py
    log_repository.py
  services/
    task_service.py
    result_service.py
    report_service.py
    vector_store.py
    object_storage.py
    telemetry_service.py
  mq/
    broker.py
    kafka_adapter.py
    rabbitmq_adapter.py
    consumer.py
  tools/
    base.py
    diff_analyzer.py
    sql_risk_checker.py
    api_breaking_checker.py
    incident_search.py
    test_coverage_checker.py
    config_change_checker.py
    registry.py
  graph/
    runner.py
    builder.py
    nodes/
      diff_parse.py
      change_classifier.py
      rule_check.py
      rag_retrieval.py
      tool_execution.py
      risk_scoring.py
      report_generator.py
      human_gate.py
  telemetry/
    metrics.py
    events.py
    tracing.py
  tests/
    unit/
    graph/
    integration/
  scripts/
    run_graph.py
    mock_consumer.py
```
- `pyproject.toml` + `uv.lock` + `.env.example` 放在 `python/` 根目录。
- `docs/api-contract.md` 存放 DTO/枚举说明，供 Java/前端共享。

## 4. HTTP 与 MQ 接口
### 4.1 HTTP 路由
- `POST /ai/review/sync`
  - 输入：`ReviewRequest`（taskId、projectId、repo、branch、commit/diff、mode、riskPreferences、metadata、traceId）。
  - 流程：
    1. `TaskService.mark_processing(taskId)`（若非异步任务则创建临时记录）。
    2. 调用 `graph_runner.run_sync(payload)`。
    3. `ResultService.persist_sync_result()`（写 MySQL/Redis/日志）。
    4. 返回 `ReviewResult`（riskScore、riskBreakdown、recommendations、reportUrl、needHumanReview、ragStatus、tier、traceId）。
- `POST /ai/review/async`
  - 输入：同 `ReviewRequest`；若未提供 taskId 则生成 UUID。
  - 流程：
    1. `TaskService.enqueue(task)` → `status=QUEUED`。
    2. Redis 设置幂等键 `review:task:{id}`。
    3. `MessageBroker.publish("review.task.created", payload)`。
    4. 返回 `{ taskId, status: QUEUED }`。
- `POST /ai/review/handoff/{taskId}`
  - 输入：`HumanDecision`（`decision=approved|changes_requested|reject`，`comment`）。
  - 流程：`TaskService.handle_handoff()` 更新状态，驱动 Graph 继续或收敛。
- `GET /ai/health`
  - 返回服务健康指标（DB/MQ/Redis/MinIO/LLM 状态）。

### 4.2 MQ 消费器
- `mq/consumer.py`
  - 初始化 `MessageBroker`（根据 Settings 选择 Kafka/RabbitMQ）。
  - 订阅 `review.task.created` 主题。
  - Handler：
    1. `TaskService.start_processing(taskId)`。
    2. `graph_runner.run_async(task_payload)`。
    3. 成功：`ResultService.persist_async_result()` → `MessageBroker.publish("review.task.result", result)`。
    4. HumanGate：若 `NEED_REVIEW`，写 Redis `review:handoff:{taskId}` 并等待人工回调。
    5. 失败：记录日志 → 重试（指数退避 + Redis 计数）→ 超出阈值写 DLQ (`review.task.deadletter`) 并通知 Java。
- Kafka 适配：`kafka-python`；RabbitMQ 适配：`aio-pika`；接口统一 `publish/consume/ack/nack`。

## 5. 服务层与数据访问
### 5.1 存储
- MySQL（SQLAlchemy 或 async SQLModel）：
  - `review_task`：字段 `id`, `project_id`, `repo`, `mode`, `status`, `payload`, `retry_count`, `trace_id`, `created_at`, `updated_at`。
  - `review_result`：`task_id`, `risk_score`, `risk_breakdown (JSON)`, `recommendations (JSON)`, `report_url`, `rag_status`, `tier`, `need_human_review`, `raw_output`。
  - `review_log`：`id`, `task_id`, `node`, `input`, `output`, `duration_ms`, `status`, `timestamp`, `metadata`。
- Redis：
  - `review:task:{id}` 幂等 & 状态缓存。
  - `review:handoff:{id}` 人工待办。
  - `review:retry:{id}` 记录 MQ 重试次数。

### 5.2 Service 说明
- `TaskService`
  - `enqueue(request)`
  - `mark_processing(task_id)` / `mark_completed(task_id, status)`
  - `handle_handoff(task_id, decision)`
- `ResultService`
  - `persist_sync_result(task_id, result)`
  - `persist_async_result(task_id, result)`
  - `notify_java(task_id, result)`（HTTP 回调或 MQ 结果 topic）
- `ReportService`
  - `generate_markdown(payload)` → `generate_html(markdown)`
  - `upload_to_storage(project, task_id, html)` → MinIO 签名 URL
- `VectorStoreService`
  - `embed(texts)`、`upsert(documents)`、`query(query, filters)`；内部根据配置选择 Milvus/pgvector/Qdrant 客户端。
- `TelemetryService`
  - `record_node_metrics(task_id, node_name, duration, status)`
  - `log_prompt(task_id, node_name, prompt, response)`
  - `emit_event(event_type, payload)`（对接告警系统）。

## 6. LangGraph Workflow
```
DiffParse -> ChangeClassifier -> RuleCheck -> RAGRetrieval -> ToolExecution -> RiskScoring -> ReportGenerator -> HumanGate
```
- 每个节点定义 `InputModel` / `OutputModel`（Pydantic），便于测试与日志记录。
- `graph/builder.py` 负责将节点连线并注入依赖。

### 节点职责
1. **DiffParseNode**
   - 输入：原始 diff / PR payload。
   - 输出：`ParsedDiff`（文件列表、每段变更、统计）。
2. **ChangeClassifierNode**
   - 使用路径/内容规则或模型区分 controller/service/sql/config/其他，生成 `change_summary`。
3. **RuleCheckNode**
   - 调用内建规则和静态分析工具（SQL/API/配置/测试）→ `rule_findings`。
   - 若 LLM 不可用，标记 `tier="RULE_ONLY"` 并作为最终结果。
4. **RAGRetrievalNode**
   - 调用 `VectorStoreService.query` 获取历史事故/规范上下文，输出 `retrieval_context`。
   - 异常时 `rag_status="DEGRADED"`，并继续流程。
5. **ToolExecutionNode**
   - 通过 `ToolRegistry` 调 `analyze_diff`、`check_sql_risk`、`check_api_breaking`、`search_incident_cases`、`check_test_coverage`、`get_config_changes`。
   - 汇总 `tool_findings`，记录 `ToolLog`。
6. **RiskScoringNode**
   - 综合 `rule_findings`、`tool_findings`、`retrieval_context` 计算多维风险评分，输出 `riskScore`、`riskBreakdown[]`、`needHumanReview`。
7. **ReportGeneratorNode**
   - 调 `ReportService` 生成 Markdown & HTML，上传 MinIO，输出 `report_url`。
8. **HumanGateNode**
   - 若 `needHumanReview`，写 Redis 待办并返回 `status=NEED_REVIEW`；否则 `status=SUCCEEDED`。
   - 支持 `resume(task_id, decision)` 接口继续流程。

## 7. Tool 体系
- `tools/base.py`：
  - `class Tool(Protocol)` with `name`, `input_model`, `output_model`, `async def run(self, input, context)`。
- `tools/registry.py`：注册所有工具，支持：
  - `get(tool_name)`
  - `run(tool_name, input, context)`（附带日志和重试）。
- 现有工具：
  - `DiffAnalyzerTool`
  - `SQLRiskCheckerTool`
  - `APIBreakingCheckerTool`
  - `IncidentSearchTool`
  - `TestCoverageCheckerTool`
  - `ConfigChangeCheckerTool`
- MCP Tool 支持：`MCPToolAdapter` 实现 Tool 接口，通过 MCP 客户端调用外部工具。

## 8. 报告生成与 MinIO
- `ReportService` 使用 Jinja2 模板：
  - Markdown 模板：结构化 sections（概览、风险分布、维度说明、incident 列表、推荐行动）。
  - HTML 模板：在 Markdown 基础上渲染 CSS（可内联），支持图表/表格。
- `services/object_storage.py`
  - `class ObjectStorageClient`：`upload_report(project, task_id, html)`，返回 URL。
  - 默认实现 `MinioClient`，路径 `reports/{project}/{taskId}.html`。
- 结果写入：`review_result.report_url = signed_url`，并在 `review_log` 记录报告生成节点输出。

## 9. Human-in-the-loop 细节
- HumanGate 根据 `riskScore`、`riskBreakdown`、`policy_rules` 判定：
  - 超阈值 → 需要人工确认。
  - 特定模块（如支付/关键配置） → 强制人工。
- `TaskService` 把待办写 MySQL（`review_task.status=NEED_REVIEW`）和 Redis（`review:handoff:{taskId}`），可供 Java/前端拉取。
- 人工操作流程：
  1. 前端/Java 显示待办，人工点“通过/驳回/要求修改”。
  2. Java 调用 `/ai/review/handoff/{taskId}` 或发 MQ `review.task.handoff`。
  3. Python 接收后，若 `approved` → `graph_runner.resume_from_human(taskId, decision)`；若 `reject` → `status=FAILED`。
  4. 所有结果写 `review_log`（包括人工 comment）。

## 10. Observability & 降级
- 每个节点执行时：
  - 开始前写 `NodeLog`（timestamp, input_hash）。
  - 结束后记录 `duration_ms`, `status`, `output_summary`。
- `telemetry/metrics.py` 提供：
  - `record_latency(metric_name, value, labels)`
  - `increment_counter(metric_name, labels)`
- `telemetry/events.py`：
  - `emit(event_type, payload)` → 发送到 Kafka topic 或告警系统。
- 降级策略：
  - LLM 不可用 → `tier="RULE_ONLY"`，风险说明来自规则/工具。
  - 向量库异常 → `ragStatus="DEGRADED"`，继续流程。
  - MQ 发布失败 → Redis 记录次数，重试 + DLQ。
  - MinIO 上传失败 → 重试，仍失败则返回无报告但状态 `SUCCEEDED_WITH_WARNINGS`。

## 11. 测试与验证
- **单元测试**：
  - Service 层：TaskService、ResultService、ReportService、VectorStoreService。
  - Tool 抽象：ToolRegistry、各 Tool 输入输出。
  - LangGraph 节点：为每个节点编写独立测试。
- **流程测试**：`tests/graph/test_risk_pipeline.py` 使用 Mock Tool/LLM，验证 Diff→HumanGate 完整链路及降级路径。
- **集成测试**：
  - 使用 docker-compose 启动 MySQL/Redis/MinIO/向量库 + Kafka/RabbitMQ。
  - 运行 FastAPI + MQ Consumer，提交同步/异步请求，断言任务状态、报告生成、HumanGate 处理。
- **脚本工具**：
  - `scripts/mock_consumer.py`：模拟 MQ 任务，验证消费者逻辑。
  - `tools/run_graph.py --task <id>`：本地调试 Graph，查看节点日志。

## 12. 发布与运行
- 本地开发：
  - `uv sync`
  - `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
  - `python mq/consumer.py`
  - `pytest`
- 生产部署：
  - 构建 Docker 镜像（入口包含 FastAPI + MQ Consumer，或分成两个容器）。
  - 配置健康检查（HTTP + MQ 心跳）。
  - 使用 Kubernetes 部署（Deployment + HPA + ConfigMap/Secret）；MinIO/Redis/Kafka 等作为外部依赖。
  - 监控指标：请求/任务量、LangGraph latency、Tool 成功率、HumanGate 比例、降级次数。

## 13. 风险与后续工作
- 现阶段工具逻辑可能为占位，后续需与业务团队补全真实逻辑/规则。
- HumanGate 依赖跨端协调，需要 Java/前端提供可视化操作入口。
- 向量库/LLM 具体供应商未定，需通过配置抽象确保可替换。
- 需定期同步 README/CLAUDE 中的命令、契约与架构描述。

## 14. 结论
此设计文档为 Python AI 层首次落地提供完整骨架：自 HTTP/MQ 接口到 LangGraph 节点及工具抽象、报告生成、Human-in-the-loop、观测与降级。按照该设计实施，可与 Java/前端团队并行推进，逐步替换占位实现为真实模型与规则，最终支撑 AI Code Review Sentinel 的双栈协作与风险分析闭环。
