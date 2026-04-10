# 异步审查链路设计（2026-04-10）

## 背景与目标
- 在现有 Spring Boot 同步审查基础上扩展异步模式，支持大批量 PR 审查。
- 兼容 Kafka 与 RabbitMQ，通过 Spring Cloud Stream 抽象 MQ 通道。
- 由 Java 投递任务 → Python LangGraph 消费 → Python 完成后经回调接口通知 Java，前端通过查询接口获取状态。

## 高层流程
1. 前端调用 `POST /api/review/async`（含 ReviewSyncRequest 相同字段，`mode=ASYNC`）。
2. Java `ReviewTaskService` 生成 taskId：
   - 入库 MySQL `review_task`（taskId、projectId、status=PENDING、mode=ASYNC、priority 等）。
   - 写入 Redis `async:task:{taskId}` = `PENDING`（TTL 24h）并设置幂等键（如 request hash）。
   - 通过 `AsyncReviewPublisher` 投递 `ReviewTaskMessage` 至 `review-tasks` 主题/队列。
3. Python AI 层消费消息，执行 LangGraph；完成后向 Java `/api/review/callback/result` 发送 `ReviewResultMessage`（HTTP POST，带 `X-Callback-Token`）。
4. Java 回调处理逻辑：
   - 验证 token 与 traceId，解析 payload；
   - 更新 MySQL `review_result`、`review_task.status`（SUCCESS/FAILED/HUMAN_REVIEW）；
   - 刷新 Redis 状态并记录日志；
   - 可选地再投递 `review-results` MQ 供后续扩展。
5. 前端通过 `GET /api/review/tasks/{taskId}` 查询，Java 优先读 Redis，未命中则查询 MySQL。

## 组件职责
### Controller 层
- **AsyncReviewController**
  - `POST /api/review/async`：校验请求、鉴权，调用 `ReviewTaskService.createAsyncTask`，返回 `{ taskId }`。
  - `GET /api/review/tasks/{taskId}`：调用 `ReviewTaskService.getTaskStatus`，返回状态与最近结果摘要。
- **ReviewCallbackController**
  - `POST /api/review/callback/result`：接收 Python 回调（`ReviewResultMessage`），校验 Header 后委托 `ReviewResultService` 处理。

### Service 层
- **ReviewTaskService**
  - 负责 taskId 生成、MySQL/Redis 写入、调用 `AsyncReviewPublisher`。
  - 查询接口聚合 Redis + MySQL，并处理不存在/超时场景。
- **ReviewResultService**
  - 更新 `review_result` 与 `review_task` 状态，写入 Redis 缓存，触发必要的通知（可后续扩展）。
- **AsyncReviewPublisher**
  - Spring Cloud Stream `@ServiceActivator`/`StreamBridge` 封装，向 `reviewTask-out-0` channel 发送消息。
- **Audit/Logging Service（可选）**
  - 负责记录 traceId、请求-响应关联、异常。

### Repository 与实体
- **MySQL 表**
  - `review_task(task_id PK, project_id, project_name, submitter, status ENUM, mode ENUM, priority, created_at, updated_at, trace_id)`
  - `review_result(id PK, task_id FK, risk_score DECIMAL, risk_summary VARCHAR, need_human_review BOOL, details JSON, logs JSON, error_code, error_message, created_at)`
  - `review_log` 可记录状态变更或审查日志（后续扩展）。
- **Redis Key**
  - `async:task:{taskId}` → `{"status":"PENDING","updatedAt":...}`
  - `async:inflight:{projectId}` 作为限流（可选）。

## 消息格式
### ReviewTaskMessage
```json
{
  "taskId": "uuid",
  "projectId": "proj-1",
  "projectName": "name",
  "prUrl": "http://...",
  "diffContent": "base64 diff",
  "language": "java",
  "mode": "ASYNC",
  "metadata": {"submitter": "alice", "priority": "HIGH"},
  "traceId": "trace-123"
}
```
- Header: `content-type=application/json`, `x-source=java`。
- `diffContent` 可压缩+Base64 以控制大小。

### ReviewResultMessage（Python → Java HTTP 回调）
```json
{
  "taskId": "uuid",
  "status": "SUCCESS",
  "riskScore": 0.9,
  "riskSummary": "...",
  "needHumanReview": false,
  "details": ["..."],
  "logs": ["node timeline"],
  "traceId": "trace-123",
  "error": {"code": "PY_TIMEOUT", "message": "..."}
}
```
- Header: `X-Callback-Token`, `X-Trace-Id`。
- `status=FAILED` 时仅需 `error` 字段。

### Spring Cloud Stream 配置提示
```yaml
spring:
  cloud:
    stream:
      defaultBinder: kafka # or rabbit
      bindings:
        reviewTask-out-0:
          destination: review-tasks
          contentType: application/json
        reviewResult-out-0:
          destination: review-results (可选)
      kafka.binder.brokers: localhost:9092
      rabbit.binder.addresses: localhost:5672
```

## 状态机与异常处理
- 状态：`PENDING -> PROCESSING -> SUCCESS/FAILED/HUMAN_REVIEW`。
  - `PROCESSING` 在 Python 消费后即可更新（可由 Python回调告知开始处理或由 Java 通过心跳更新）。
- Java 端超时策略：
  - Redis TTL + 定时任务扫描 `review_task`，若超过 SLA 未完成则标记 `FAILED` 并通知用户。
- MQ 投递失败：Spring Cloud Stream 重试/DLQ，超过重试次数写 `review_task` 为 `FAILED`。
- 回调失败：Python 可重试；Java 提供幂等回调（通过 taskId + Redis 锁确保一次更新）。

## 安全与鉴权
- 入口 API 复用现有 `X-API-Key` 鉴权。
- 回调接口：
  - 使用独立 `X-Callback-Token`（配置项 `security.callback-token`）。
  - 校验 traceId 与 taskId 是否存在，防止伪造。
  - 记录访问日志以便审计。

## 观测与日志
- 使用 traceId 贯穿 Controller、Service、Publisher、回调处理、MQ 消费日志。
- 在 `review_task`、`review_result` 表记录关键信息以供审计。
- 可在 `application.yml` 中为 Spring Cloud Stream 和 WebClient（回调）开启 DEBUG 日志配置。

## 测试策略
1. **Service 单测**：Mock Repository、RedisTemplate、StreamBridge，覆盖创建任务、状态查询、回调处理。
2. **Controller 层测试**：MockMvc 验证鉴权、请求体校验、回调签名校验。
3. **集成测试（后续）**：使用 Testcontainers Kafka/Rabbit 验证消息投递；或引入 Spring Cloud Stream Test Binder。
4. **契约测试**：与 Python 团队共用消息/回调 schema（可用 JSON Schema/Proto）。

## 后续扩展点
- 任务优先级与并发控制：基于 Redis 限流键或 MQ 多队列。
- 结果通知机制：集成 WebSocket/SSE 或外部通知服务。
- 人工复核流程：若 `needHumanReview=true`，自动写入 `review_task` 的审批状态并触发前端提醒。
