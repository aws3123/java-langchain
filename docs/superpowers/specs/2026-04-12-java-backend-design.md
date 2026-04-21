# Java 后端并行开发阶段设计（Review Stub + 契约草案）

## 1. 背景与目标
- 项目：AI Code Review Sentinel，三端并行推进（前端 / Java / Python AI）。
- 当前仓库处于空骨架阶段，Java 后端需率先提供可联调的 REST stub，以支撑前端开发与后续 Python AI 接入。
- 目标：搭建单体 Spring Boot 分层结构、定义 Review 相关 DTO/枚举、实现同步/异步审查接口、内存模拟任务状态与结果、兼顾前端与 Python AI 契约。
- 本轮不包含真实数据库、Redis、MQ、AI 接入，实现均以内存与固定数据模拟；待契约稳定后逐步替换。

## 2. 架构与模块划分
```
backend/
  src/main/java/com/acme/review
    ReviewBackendApplication.java
    config/
      ExecutorConfig.java
      StreamConfig.java
      JacksonConfig.java
    controller/
      ReviewController.java        # 前端面向接口（/api/...）
      ReviewTaskController.java    # task/log/result 查询
      ReviewHandoffController.java # Python 回调与 handoff
    dto/
      ReviewRequestDTO.java
      ReviewResultDTO.java
      ReviewTaskDTO.java
      ReviewLogDTO.java
      ReviewTaskStatus.java
      ReviewAsyncResponseDTO.java
    service/
      ReviewService.java           # 同步审查入口
      ReviewTaskService.java       # 任务管理
      ReviewHandoffService.java    # 处理 AI 回调 / handoff
      PythonAiClient.java          # 调用 Python AI stub
    repository/
      InMemoryTaskRepository.java  # ConcurrentHashMap 存储
      InMemoryResultRepository.java
      InMemoryLogRepository.java
    messaging/
      InMemoryQueuePublisher.java  # Supplier stub
      AsyncTaskSimulator.java      # ScheduledExecutor 模拟
```
- **入口层**：`ReviewController`（同步/异步）、`ReviewTaskController`（任务/日志/结果查询）、`ReviewHandoffController`（处理 `/ai/review/*` 及回调）。
- **应用服务层**：抽象同步/异步逻辑，协调存储、队列与 Python stub；未来可直接替换为真实 DAO/MQ。
- **基础设施层**：使用 `ConcurrentHashMap` + `ScheduledExecutorService` 模拟 H2/Redis 与 MQ 消费。
- **客户端层**：`PythonAiClient` 包装对 Python AI 层的 HTTP 调用；当前直接返回固定 JSON。

## 3. DTO 与接口契约（草案）
### 3.1 数据结构
- `ReviewRequestDTO`
  ```json
  {
    "projectId": "string",
    "prNumber": "string",
    "diffUrl": "string",
    "branch": "string",
    "author": "string",
    "mode": "SYNC" | "ASYNC",
    "payload": {
      "files": [ ... ],
      "description": "string"
    }
  }
  ```
- `ReviewResultDTO`
  ```json
  {
    "taskId": "string",
    "summary": "string",
    "riskLevel": "LOW" | "MEDIUM" | "HIGH" | "UNKNOWN",
    "scores": {
      "impact": 0-100,
      "sql": 0-100,
      "api": 0-100,
      "tests": 0-100
    },
    "recommendations": ["string"],
    "mode": "stub" | "live",
    "createdAt": "ISO timestamp"
  }
  ```
- `ReviewTaskDTO`
  ```json
  {
    "taskId": "string",
    "status": "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED",
    "progress": 0-100,
    "submittedAt": "ISO timestamp",
    "completedAt": "ISO timestamp | null"
  }
  ```
- `ReviewLogDTO`
  ```json
  {
    "taskId": "string",
    "entries": [
      {
        "timestamp": "ISO",
        "stage": "diff_parse" | "rag" | "llm" | "handoff",
        "message": "string",
        "level": "INFO" | "WARN" | "ERROR"
      }
    ]
  }
  ```
- `ReviewAsyncResponseDTO`：`{"taskId": "string", "status": "QUEUED"}`。

### 3.2 REST API（对前端）
| 方法 | URL | 描述 | 请求 | 响应 |
| --- | --- | --- | --- | --- |
| POST | `/api/review/sync` | 同步审查 | `ReviewRequestDTO`（mode=SYNC） | `ReviewResultDTO` |
| POST | `/api/review/async` | 异步审查 | `ReviewRequestDTO`（mode=ASYNC） | `ReviewAsyncResponseDTO` |
| GET | `/api/tasks/{id}` | 获取任务 | - | `ReviewTaskDTO` |
| GET | `/api/logs/{id}` | 获取日志 | - | `ReviewLogDTO` |
| GET | `/api/results/{id}` | 获取结果 | - | `ReviewResultDTO` |
| POST | `/api/handoff/{id}` | 触发人工 handoff（占位） | `{ "decision": "APPROVED" | ... }` | `202 Accepted` |

### 3.3 Java ↔ Python 接口
| 方法 | URL | 描述 |
| --- | --- | --- |
| POST | `/ai/review/sync` | Java 调 Python，同步返回 `ReviewResultDTO`（当前 stub）。|
| POST | `/ai/review/async` | Java 投递异步任务到 Python，返回 `{ accepted: true }`。|
| POST | `/ai/review/result` | Python 回调 Java，提交结果 + taskId。|

上述契约将在 `docs/api-contract.md` 落地前作为临时标准。

## 4. 数据流与任务模拟
### 4.1 同步链路
1. `ReviewController.syncReview` 校验请求，确保 `mode=SYNC`。
2. `ReviewService` 调用 `PythonAiClient.syncReview`；当前直接返回固定 JSON，可读取 `src/test/resources/__fixtures__/review-result.json`。
3. 服务层补充 `taskId=UUID`、`mode=stub` 并返回给前端。
4. 若 Python stub 异常或超时，捕获后生成 fallback `ReviewResultDTO`（`riskLevel=UNKNOWN`、`summary="AI service unavailable"`）。

### 4.2 异步链路
1. `ReviewController.asyncReview` 将请求交给 `ReviewTaskService.createTask`。
2. 任务服务生成 `taskId`、存入 `InMemoryTaskRepository`（status=QUEUED，progress=0），记录基础日志。
3. `InMemoryQueuePublisher` 将任务放入 `BlockingQueue<ReviewTask>`。
4. `AsyncTaskSimulator`（`@Scheduled` 或 `ExecutorConfig` 提供的 `ScheduledExecutorService`）轮询队列：
   - 将任务状态设为 RUNNING，模拟调用 `PythonAiClient.asyncReview`。
   - 设定延迟（如 3 秒）后调用 `ReviewHandoffService.completeTask(taskId, stubResult)`，写入结果 Map、日志并将任务标记为 COMPLETED。
5. 若抛异常则调用 `ReviewTaskService.markFailed`，任务状态=FAILED；日志记录错误。前端继续通过 `/api/tasks/{id}`、`/api/logs/{id}`、`/api/results/{id}` 轮询。
6. 未来接入真实 Python 时，只需将 `InMemoryQueuePublisher` 换成 Spring Cloud Stream Kafka/RabbitMQ 实现，并把 `AsyncTaskSimulator` 替换为 Listener；`ReviewHandoffController` 则成为真正 HTTP 回调入口。

## 5. 错误处理与降级
- Controller 层使用 `@Valid` + 自定义 `@NotBlank` 注解，失败返回 `400` + `{ "code": "ERR_INVALID_REQUEST", "message": "..." }`。
- `PythonAiClient` 捕获 `RestClientException` / `TimeoutException`，抛出自定义 `AiClientException`。同步模式下由 `ReviewService` 统一降级；异步模式下在 `AsyncTaskSimulator` 捕获并触发 `markFailed`。
- 所有响应包含 `mode` 字段（`stub`/`live`），前端可根据 `mode=stub` 展示实验提示。
- Map 存储使用 `ConcurrentHashMap`，任务状态更新通过 `synchronized` 或 `AtomicReference`，确保单任务状态流为 `QUEUED -> RUNNING -> COMPLETED/FAILED`。
- 日志（`ReviewLogDTO`）集中在 `ReviewTaskService.appendLog`：记录 stage、level、消息；错误时 level=ERROR。

## 6. 测试策略
- **单元测试**
  - `ReviewServiceTest`：模拟 `PythonAiClient` 成功/异常，验证降级行为。
  - `ReviewTaskServiceTest`：验证任务创建、状态更新、失败标记、日志写入。
  - `AsyncTaskSimulatorTest`：使用短延迟执行器，验证任务自动转入 COMPLETED 并产生结果。
- **接口测试**
  - `ReviewControllerTest`：`MockMvc` 调 `/api/review/sync|async`，断言 HTTP 状态与响应结构。
  - `ReviewTaskControllerTest`：创建任务后查询 `/api/tasks/{id}`、`/api/logs/{id}`、`/api/results/{id}`。
  - 可选 `@SpringBootTest` + `TestRestTemplate` 编排一个完整 async 测试：提交请求 → 等待模拟线程 → 查询结果。
- **Fixtures**：在 `backend/src/test/resources/__fixtures__` 中放置 `review-request.json`、`review-result.json` 等，供 `PythonAiClient` stub 与测试共享。

## 7. 后续扩展路线
1. **契约文档**：根据本设计在 `docs/api-contract.md` 补充正式字段说明与示例。
2. **真实存储**：逐步将 `InMemory*Repository` 替换为 JPA/MyBatis + H2/MySQL；同时引入 Redis 缓存。
3. **MQ/异步通道**：把 `InMemoryQueuePublisher`/`AsyncTaskSimulator` 替换为 Spring Cloud Stream + Kafka/RabbitMQ，接入真实 Python 消费者。
4. **鉴权与模式切换**：引入 Spring Security + JWT，`mode` 字段控制 stub/live；可在配置中切换。
5. **可观测性**：集成 Micrometer + OpenTelemetry，记录任务状态、Python 调用耗时、降级次数。
6. **Handoff 流程**：实现 `/api/handoff/{id}` 与 `/ai/review/result` 的完整序列，支持人工确认与 Python 回调。

---
本文档经自检：无占位符、各章节互相一致，范围限定于“后端 stub + 契约草案”，可直接指导后续实现阶段。