# Backend Async RabbitMQ Dispatch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 Java 后端把 `/api/review/async` 从“仅落库”升级为“真实 RabbitMQ 投递”，并在投递失败时按约定返回 `503` 且保留失败任务审计信息。

**Architecture:** 基于现有 Spring Cloud Stream 绑定 `reviewTask-out-0`，在 `ReviewService.runAsyncReview` 内调用 `StreamBridge` 发送异步消息。发送失败时在同请求链路内把任务置为 `FAILED`、写入 `ReviewResult` 失败记录，再抛出专用异常交由 `GlobalExceptionHandler` 映射为 `503`。成功路径维持 `202 + QUEUED` 不变。

**Tech Stack:** Java 17, Spring Boot 3.2, Spring Cloud Stream, RabbitMQ binder, Spring MVC Test, Mockito, JUnit 5

---

## File Structure

- Create: `backend/src/main/java/com/acme/review/dto/ReviewTaskMessage.java`
  - 异步发送到 MQ 的消息载体，封装任务最小上下文（`taskId/projectId/projectName/traceId/mode`）。
- Create: `backend/src/main/java/com/acme/review/exception/AsyncDispatchException.java`
  - 表达“异步任务投递 MQ 失败”的业务异常，携带 `taskId` 供错误响应与审计使用。
- Modify: `backend/src/main/java/com/acme/review/service/ReviewService.java`
  - 注入 `StreamBridge`，实现 `runAsyncReview` 的发送成功/失败分支、失败落库和 traceId 贯通。
- Modify: `backend/src/main/java/com/acme/review/exception/GlobalExceptionHandler.java`
  - 新增 `AsyncDispatchException -> 503` 映射，错误类型 `MessageQueueUnavailable`。
- Modify: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`
  - 以 TDD 覆盖 `send=true`、`send=false`、`send抛异常` 三条关键路径。
- Modify: `backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java`
  - 覆盖 `/api/review/async` 投递失败返回 `503` 与错误体字段。

---

### Task 1: 先写失败测试锁定异步投递行为

**Files:**
- Modify: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`
- Test: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`

- [ ] **Step 1: 写 `runAsyncReview` 成功/失败分支的失败测试**

```java
@Mock
private StreamBridge streamBridge;

@Test
void shouldQueueTaskWhenPublishSucceeds() {
    when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class))).thenReturn(true);

    ReviewAsyncResponse response = reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC));

    assertThat(response.getStatus()).isEqualTo("QUEUED");
    verify(streamBridge).send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class));
}

@Test
void shouldMarkFailedAndThrowWhenPublishReturnsFalse() {
    when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class))).thenReturn(false);

    assertThatThrownBy(() -> reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC)))
            .isInstanceOf(AsyncDispatchException.class)
            .hasMessageContaining("taskId=");

    ArgumentCaptor<ReviewTask> taskCaptor = ArgumentCaptor.forClass(ReviewTask.class);
    verify(reviewTaskRepository, atLeast(2)).save(taskCaptor.capture());
    assertThat(taskCaptor.getAllValues().get(taskCaptor.getAllValues().size() - 1).getStatus())
            .isEqualTo(ReviewTaskStatus.FAILED);

    ArgumentCaptor<ReviewResult> resultCaptor = ArgumentCaptor.forClass(ReviewResult.class);
    verify(reviewResultRepository).save(resultCaptor.capture());
    assertThat(resultCaptor.getValue().getErrorCode()).isEqualTo("MQ_PUBLISH_FAILED");
}

@Test
void shouldMarkFailedAndThrowWhenPublishThrows() {
    when(streamBridge.send(eq("reviewTask-out-0"), any(ReviewTaskMessage.class)))
            .thenThrow(new RuntimeException("rabbit down"));

    assertThatThrownBy(() -> reviewService.runAsyncReview(sampleRequest(ReviewMode.ASYNC)))
            .isInstanceOf(AsyncDispatchException.class)
            .hasMessageContaining("rabbit down");
}
```

- [ ] **Step 2: 运行单测并确认失败（红灯）**

Run:
```bash
mvn -Dtest=ReviewServiceTest test
```
Expected:
- FAIL，报错应包含 `StreamBridge`/`ReviewTaskMessage`/`AsyncDispatchException` 未定义或行为断言不满足。

- [ ] **Step 3: 提交仅测试改动（红灯提交）**

```bash
git add backend/src/test/java/com/acme/review/service/ReviewServiceTest.java
git commit -m "test: define async MQ dispatch behavior for review service"
```

---

### Task 2: 增加最小领域对象支撑测试编译

**Files:**
- Create: `backend/src/main/java/com/acme/review/dto/ReviewTaskMessage.java`
- Create: `backend/src/main/java/com/acme/review/exception/AsyncDispatchException.java`
- Test: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`

- [ ] **Step 1: 创建 MQ 消息 DTO**

```java
package com.acme.review.dto;

public record ReviewTaskMessage(
        String taskId,
        String projectId,
        String projectName,
        String traceId,
        String mode
) {
}
```

- [ ] **Step 2: 创建异步投递异常类型**

```java
package com.acme.review.exception;

public class AsyncDispatchException extends RuntimeException {

    private final String taskId;

    public AsyncDispatchException(String taskId, String message) {
        super(message);
        this.taskId = taskId;
    }

    public AsyncDispatchException(String taskId, String message, Throwable cause) {
        super(message, cause);
        this.taskId = taskId;
    }

    public String getTaskId() {
        return taskId;
    }
}
```

- [ ] **Step 3: 运行测试确认从“编译错误”进入“行为失败”**

Run:
```bash
mvn -Dtest=ReviewServiceTest test
```
Expected:
- 仍 FAIL，但不再是类缺失编译错误，转为 `runAsyncReview` 行为断言失败。

- [ ] **Step 4: 提交对象定义**

```bash
git add backend/src/main/java/com/acme/review/dto/ReviewTaskMessage.java backend/src/main/java/com/acme/review/exception/AsyncDispatchException.java
git commit -m "feat: add async dispatch message and exception types"
```

---

### Task 3: 实现 ReviewService 异步真实投递与失败落库

**Files:**
- Modify: `backend/src/main/java/com/acme/review/service/ReviewService.java`
- Modify: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`
- Test: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`

- [ ] **Step 1: 在 `ReviewService` 注入 `StreamBridge` 并补全异步发送逻辑**

```java
import com.acme.review.dto.ReviewTaskMessage;
import com.acme.review.exception.AsyncDispatchException;
import org.slf4j.MDC;
import org.springframework.cloud.stream.function.StreamBridge;

private static final String TRACE_ID_KEY = "traceId";
private static final String ASYNC_OUTPUT_BINDING = "reviewTask-out-0";

private final StreamBridge streamBridge;

public ReviewService(
        WebClient pythonWebClient,
        PythonClientProperties pythonClientProperties,
        ReviewTaskRepository reviewTaskRepository,
        ReviewResultRepository reviewResultRepository,
        StreamBridge streamBridge
) {
    this.pythonWebClient = pythonWebClient;
    this.pythonClientProperties = pythonClientProperties;
    this.reviewTaskRepository = reviewTaskRepository;
    this.reviewResultRepository = reviewResultRepository;
    this.streamBridge = streamBridge;
}

public ReviewAsyncResponse runAsyncReview(ReviewSyncRequest request) {
    ReviewTask task = ReviewTask.fromRequest(UUID.randomUUID().toString(), request);
    task.setStatus(ReviewTaskStatus.PENDING);
    task.setTraceId(resolveTraceId());
    reviewTaskRepository.save(task);

    ReviewTaskMessage message = new ReviewTaskMessage(
            task.getTaskId(),
            task.getProjectId(),
            task.getProjectName(),
            task.getTraceId(),
            task.getMode()
    );

    try {
        boolean sent = streamBridge.send(ASYNC_OUTPUT_BINDING, message);
        if (!sent) {
            throw buildDispatchException(task, "StreamBridge returned false when sending review task", null);
        }
        return new ReviewAsyncResponse(task.getTaskId(), "QUEUED");
    } catch (AsyncDispatchException ex) {
        throw ex;
    } catch (Exception ex) {
        throw buildDispatchException(task, "Failed to publish review task to MQ", ex);
    }
}

private AsyncDispatchException buildDispatchException(ReviewTask task, String reason, Throwable cause) {
    task.setStatus(ReviewTaskStatus.FAILED);
    reviewTaskRepository.save(task);

    ReviewResult failedResult = new ReviewResult();
    failedResult.setTask(task);
    failedResult.setErrorCode("MQ_PUBLISH_FAILED");
    failedResult.setErrorMessage(reason + ", taskId=" + task.getTaskId());
    reviewResultRepository.save(failedResult);

    String message = reason + ", taskId=" + task.getTaskId();
    return cause == null
            ? new AsyncDispatchException(task.getTaskId(), message)
            : new AsyncDispatchException(task.getTaskId(), message, cause);
}

private String resolveTraceId() {
    String traceId = MDC.get(TRACE_ID_KEY);
    if (traceId == null || traceId.isBlank()) {
        return UUID.randomUUID().toString();
    }
    return traceId;
}
```

- [ ] **Step 2: 调整测试构造函数注入与断言细节**

```java
streamBridge = mock(StreamBridge.class);
reviewService = new ReviewService(client, properties, reviewTaskRepository, reviewResultRepository, streamBridge);
```

```java
assertThat(resultCaptor.getValue().getErrorMessage()).contains("taskId=");
```

- [ ] **Step 3: 运行服务层单测并确认通过（绿灯）**

Run:
```bash
mvn -Dtest=ReviewServiceTest test
```
Expected:
- PASS（`Tests run` 正常，`Failures: 0, Errors: 0`）。

- [ ] **Step 4: 提交服务实现与测试修正**

```bash
git add backend/src/main/java/com/acme/review/service/ReviewService.java backend/src/test/java/com/acme/review/service/ReviewServiceTest.java
git commit -m "feat: publish async review tasks via stream bridge"
```

---

### Task 4: 映射 503 错误并补充控制器测试

**Files:**
- Modify: `backend/src/main/java/com/acme/review/exception/GlobalExceptionHandler.java`
- Modify: `backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java`
- Test: `backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java`

- [ ] **Step 1: 增加 `AsyncDispatchException` 的 503 异常映射**

```java
@ExceptionHandler(AsyncDispatchException.class)
public ResponseEntity<ApiError> handleAsyncDispatchException(AsyncDispatchException ex, HttpServletRequest request) {
    ApiError error = new ApiError(
            Instant.now(),
            HttpStatus.SERVICE_UNAVAILABLE.value(),
            "MessageQueueUnavailable",
            ex.getMessage(),
            request.getRequestURI(),
            extractTraceId(request)
    );
    return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(error);
}
```

- [ ] **Step 2: 在 `ReviewControllerTest` 写失败映射测试**

```java
@Test
void shouldReturnServiceUnavailableWhenAsyncDispatchFails() throws Exception {
    request.setMode(ReviewMode.ASYNC);
    Mockito.when(reviewService.runAsyncReview(any()))
            .thenThrow(new AsyncDispatchException("task-err-1", "Failed to publish, taskId=task-err-1"));

    mockMvc.perform(post("/api/review/async")
                    .header("X-API-Key", "test-key")
                    .header("X-Trace-Id", "trace-test-1")
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(objectMapper.writeValueAsString(request)))
            .andExpect(status().isServiceUnavailable())
            .andExpect(jsonPath("$.error").value("MessageQueueUnavailable"))
            .andExpect(jsonPath("$.message").value(org.hamcrest.Matchers.containsString("taskId=task-err-1")))
            .andExpect(jsonPath("$.traceId").value("trace-test-1"));
}
```

- [ ] **Step 3: 运行控制器测试确认通过**

Run:
```bash
mvn -Dtest=ReviewControllerTest test
```
Expected:
- PASS，且新增用例断言 `503` 成功。

- [ ] **Step 4: 提交异常映射与控制器测试**

```bash
git add backend/src/main/java/com/acme/review/exception/GlobalExceptionHandler.java backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java
git commit -m "feat: return 503 when async MQ dispatch fails"
```

---

### Task 5: 回归验证与联调验收

**Files:**
- Modify: （无新增代码，执行验证命令）
- Test: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`
- Test: `backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java`

- [ ] **Step 1: 运行后端定向回归测试**

Run:
```bash
mvn -Dtest=ReviewServiceTest,ReviewControllerTest,TaskControllerTest test
```
Expected:
- PASS，确保异步发送变更未破坏 task 查询接口契约。

- [ ] **Step 2: 启动服务并做 Rabbit 可用场景冒烟**

Run:
```bash
MQ_BINDER=rabbit mvn spring-boot:run
```

Request:
```bash
curl -X POST "http://localhost:8080/api/review/async" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-key" \
  -H "X-Trace-Id: trace-smoke-ok" \
  -d '{"projectId":"p1","projectName":"demo","prUrl":"https://example/pr/1","diffContent":"diff","mode":"ASYNC"}'
```
Expected:
- `HTTP/1.1 202 Accepted`
- body 包含 `"status":"QUEUED"` 与 `taskId`。

- [ ] **Step 3: 做 Rabbit 不可用场景冒烟**

操作：停止 RabbitMQ 或把连接指向不可达地址后再次请求同接口。

Expected:
- `HTTP/1.1 503 Service Unavailable`
- body 中 `error=MessageQueueUnavailable`
- `message` 包含 `taskId=`
- `traceId` 与请求头一致（`trace-smoke-fail`）

- [ ] **Step 4: 提交验收记录（如有脚本或测试更新）**

```bash
git status
```
Expected:
- 若无新增文件：工作区干净。
- 若有新增验收脚本/测试辅助：先 `git add <files>` 再提交：
```bash
git commit -m "test: verify async review 503 behavior on MQ outage"
```

---

## Self-Review

1. **Spec coverage:**
   - Rabbit 首发 binder：Task 3/5 覆盖。
   - 真实 MQ 发送：Task 3 覆盖。
   - 失败即返回 503：Task 4 覆盖。
   - 失败仍落库并可追踪 taskId：Task 3/4 覆盖。
   - 测试与验收：Task 1/4/5 覆盖。

2. **Placeholder scan:**
   - 已移除 TBD/TODO/“后续补充”类占位描述，命令、代码与预期均给出。

3. **Type consistency:**
   - 统一使用 `ReviewTaskMessage`、`AsyncDispatchException`、`MQ_PUBLISH_FAILED`、`MessageQueueUnavailable`，前后任务命名一致。
