# 后端异步 RabbitMQ 投递设计（P0-1）

## 1. 背景与目标

当前后端异步接口 `POST /api/review/async` 在 `backend/src/main/java/com/acme/review/service/ReviewService.java:86` 仅创建任务并返回 `QUEUED`，尚未真正发送 MQ。

本设计目标是在 **不扩展到 Outbox 大改造** 的前提下，补齐最小可用主链路：
- 采用 RabbitMQ 作为首发 binder（`MQ_BINDER=rabbit`）。
- 使用 Spring Cloud Stream 既有 binding：`reviewTask-out-0`（`backend/src/main/resources/application.yml:13`）。
- 保持现有接口成功语义（`202 Accepted` + `taskId` + `QUEUED`）。
- MQ 投递失败时：**立即失败**，返回 `503 Service Unavailable`；同时任务落库并标记 `FAILED`，可审计可排查。

## 2. 已确认约束（来自本轮确认）

1. 本轮先推进 P0-1，仅做后端异步 MQ 发送。
2. 首发 binder 选 RabbitMQ。
3. 投递失败时不降级为“假成功”，而是立即返回失败。
4. 即使失败也要落库并返回可追踪的 `taskId`。
5. 失败 HTTP 状态码固定为 `503`。

## 3. 方案选择与取舍

### 备选
- A. Spring Cloud Stream + `StreamBridge` 发送（推荐）
- B. 直接 `RabbitTemplate` 发送
- C. Outbox 可靠投递

### 选型结论
采用 **A（StreamBridge）**，原因：
- 与现有 `spring-cloud-stream` 配置一致，改动最小。
- 能快速达成 P0 的“真发送 + 真失败语义”。
- 避免在同一阶段引入两套消息抽象（Stream 与 RabbitTemplate 并存）。

Outbox 作为后续增强，不纳入本轮范围。

## 4. 详细设计

### 4.1 组件与代码变更

1. 新增异步消息载体 DTO（建议名：`ReviewTaskMessage`）
   - 字段：`taskId`、`projectId`、`projectName`、`traceId`、`mode`。
   - 位置：`backend/src/main/java/com/acme/review/dto/`。

2. `ReviewService` 注入 `StreamBridge`
   - 文件：`backend/src/main/java/com/acme/review/service/ReviewService.java`。
   - 发送目标：`reviewTask-out-0`。

3. `runAsyncReview` 行为调整
   - 创建任务并持久化（状态先置 `PENDING`）。
   - 写入 `traceId` 到任务实体，确保跨链路追踪。
   - 调用 `streamBridge.send(...)` 发送消息。
   - 成功返回：`new ReviewAsyncResponse(taskId, "QUEUED")`。

4. 失败异常建模
   - 新增专用异常（建议：`AsyncDispatchException`）。
   - `GlobalExceptionHandler` 新增映射：`AsyncDispatchException -> 503`。
   - 错误类别建议：`MessageQueueUnavailable`。

5. 失败落库
   - 发送失败时，将任务更新为 `FAILED`。
   - 写入 `ReviewResult` 失败记录：
     - `errorCode = MQ_PUBLISH_FAILED`
     - `errorMessage = 具体异常信息（含发送失败上下文）`

### 4.2 数据流

#### 成功路径
1. `ReviewController.runAsyncReview` 接收请求（`backend/src/main/java/com/acme/review/controller/ReviewController.java:36`）。
2. `ReviewService.runAsyncReview`：创建任务、记录 `traceId`、保存 `PENDING`。
3. 组装 `ReviewTaskMessage` 并发送至 `reviewTask-out-0`。
4. 返回 `202 Accepted` 与 `{"taskId":"...","status":"QUEUED"}`。

#### 失败路径
1. `streamBridge.send(...)` 返回 `false` 或抛异常。
2. 服务层将任务改为 `FAILED` 并落 `ReviewResult` 失败信息。
3. 抛出 `AsyncDispatchException`（消息中包含 `taskId`）。
4. 全局异常处理返回 `503`，`ApiError` 中保留 `traceId`，用于前后端排障关联。

### 4.3 契约与兼容性说明

- 成功响应契约保持不变（前端无破坏性变更）。
- 新增失败语义：`503` 明确表示 MQ 依赖不可用/不可达。
- 失败场景下客户端可从错误信息拿到 `taskId`，再查任务详情确认为 `FAILED`。

## 5. 测试设计

### 5.1 单元测试（Service）

目标文件：`backend/src/test/java/.../ReviewServiceTest`（按现有结构补充）

覆盖分支：
1. `send=true`：返回 `QUEUED`，任务为 `PENDING`。
2. `send=false`：任务置 `FAILED`，写失败结果，抛 `AsyncDispatchException`。
3. `send` 抛异常：同样 `FAILED + 失败结果 + 抛异常`。
4. 断言失败记录 `errorCode=MQ_PUBLISH_FAILED`。

### 5.2 接口/异常映射测试

目标文件：`backend/src/test/java/.../ReviewControllerTest` 或对应异常处理测试。

覆盖点：
1. 触发异步投递失败时 HTTP 状态为 `503`。
2. `ApiError` 结构正确，`traceId` 可见。
3. 错误信息包含可追踪 `taskId`。

### 5.3 最小联调验收

1. 设置 `MQ_BINDER=rabbit` 并启动 RabbitMQ。
2. 正常时调用 `POST /api/review/async`：应返回 `202` 与 `QUEUED`。
3. 停止/阻断 RabbitMQ 后再次调用：应返回 `503`。
4. 通过任务查询接口确认失败任务状态为 `FAILED` 且存在失败原因。

## 6. 风险、审计与回滚

### 风险
- 当前实现为“请求内发送”，不具备 Outbox 级别最终一致性保障。
- MQ 短时抖动会直接影响异步入口可用性（这是本轮显式选择的行为）。

### 审计
- 保留 `taskId + traceId + errorCode + errorMessage` 四元组，满足链路与故障审计。

### 回滚
- 若上线后影响过大，可临时回滚到“仅落库不发送”的旧逻辑（功能降级）。
- 回滚不涉及数据结构破坏性变更，主要是服务逻辑切换。

## 7. 非目标（本轮不做）

1. Outbox 与后台重试机制。
2. Kafka/Rabbit 双通道同轮落地。
3. Python 消费端改造。
4. 前端日志面板接入。
5. Python health 真探活与 pgvector 语义检索增强。

---

该设计限定于 P0-1 后端异步发送闭环，满足“Rabbit 首发、失败即 503、失败也可审计追踪”的当前目标。