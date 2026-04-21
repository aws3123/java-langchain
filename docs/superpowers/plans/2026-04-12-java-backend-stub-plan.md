# Java Backend Stub Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建可供前端与 Python AI 层联调的 Java Spring Boot stub，实现同步/异步审查 API、内存任务管理与回调流程。

**Architecture:** 单体 Spring Boot 3.x 应用，按 controller/service/repository/messaging/config 分层；使用 `ConcurrentHashMap` + `ScheduledExecutorService` 模拟 H2/Redis/MQ；`PythonAiClient` 负责与 Python stub 通信。

**Tech Stack:** Java 17、Spring Boot 3.x、Spring Validation、Jackson、Spring Cloud Stream（function stub）、JUnit 5、MockMvc、Concurrent Collections。

---

## 文件职责映射
- `backend/src/main/java/com/acme/review/ReviewBackendApplication.java`：Spring Boot 入口。
- `config/ExecutorConfig.java`：配置 `ScheduledExecutorService` 与 `ObjectMapper` 自定义模块。
- `config/StreamConfig.java`：声明内存队列 `Supplier`/`Consumer` stub（后续可替换为真实 MQ）。
- `config/JacksonConfig.java`：全局时区/序列化设置。
- `dto/*.java`：封装 `ReviewRequestDTO`、`ReviewResultDTO`、`ReviewTaskDTO`、`ReviewLogDTO`、`ReviewAsyncResponseDTO`、`ReviewTaskStatus`。
- `model/*.java`：域对象 `ReviewTask`、`ReviewResultRecord`、`ReviewLogEntry`。
- `repository/*.java`：`InMemoryTaskRepository`、`InMemoryResultRepository`、`InMemoryLogRepository`。
- `messaging/*.java`：`InMemoryQueuePublisher`、`AsyncTaskSimulator`。
- `service/*.java`：`PythonAiClient`、`ReviewService`、`ReviewTaskService`、`ReviewHandoffService`。
- `controller/*.java`：`ReviewController`（/api/review）、`ReviewTaskController`（/api/tasks/logs/results）、`ReviewHandoffController`（/ai/*）。
- `backend/src/test/resources/__fixtures__/*.json`：stub JSON。
- `backend/src/test/java/com/acme/review/...`：JUnit + MockMvc 测试文件。

---

### Task 1: DTO 与校验定义

**Files:**
- Create: `backend/src/test/java/com/acme/review/dto/ReviewDtoValidationTest.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewRequestDTO.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewResultDTO.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewTaskDTO.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewLogDTO.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewAsyncResponseDTO.java`
- Create: `backend/src/main/java/com/acme/review/dto/ReviewTaskStatus.java`

- [ ] **Step 1: 编写 DTO 校验与序列化失败用例**

```java
package com.acme.review.dto;

import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.validation.ConstraintViolation;
import jakarta.validation.Validation;
import jakarta.validation.Validator;
import org.junit.jupiter.api.Test;

import java.util.Map;
import java.util.Set;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class ReviewDtoValidationTest {

    private final Validator validator = Validation.buildDefaultValidatorFactory().getValidator();
    private final ObjectMapper mapper = new ObjectMapper();

    @Test
    void shouldRejectRequestWhenProjectIdMissing() {
        ReviewRequestDTO dto = ReviewRequestDTO.builder()
                .prNumber("123")
                .diffUrl("https://example/diff")
                .branch("feat")
                .author("alice")
                .mode(ReviewRequestDTO.Mode.SYNC)
                .payload(Map.of())
                .build();

        Set<ConstraintViolation<ReviewRequestDTO>> violations = validator.validate(dto);
        assertThat(violations).anyMatch(v -> v.getPropertyPath().toString().equals("projectId"));
    }

    @Test
    void shouldSerializeResultDto() throws Exception {
        ReviewResultDTO dto = ReviewResultDTO.builder()
                .taskId("task-1")
                .summary("ok")
                .riskLevel(ReviewResultDTO.RiskLevel.LOW)
                .scores(Map.of("impact", 80))
                .recommendations(java.util.List.of("add tests"))
                .mode("stub")
                .build();

        String json = mapper.writeValueAsString(dto);
        assertThat(json).contains("task-1", "stub", "LOW");
    }
}
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && mvn test -Dtest=ReviewDtoValidationTest`

Expected: 失败，提示无法实例化 DTO 类（尚未实现）。

- [ ] **Step 3: 实现 DTO 与枚举**

```java
// ReviewRequestDTO.java
package com.acme.review.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import lombok.Builder;
import lombok.Value;

import java.util.Map;

@Value
@Builder
public class ReviewRequestDTO {
    @NotBlank String projectId;
    @NotBlank String prNumber;
    @NotBlank String diffUrl;
    @NotBlank String branch;
    @NotBlank String author;
    @NotNull Mode mode;
    @NotNull Map<String, Object> payload;

    public enum Mode { SYNC, ASYNC }
}

// ReviewResultDTO.java
@Value
@Builder
public class ReviewResultDTO {
    public enum RiskLevel { LOW, MEDIUM, HIGH, UNKNOWN }

    @NotBlank String taskId;
    @NotBlank String summary;
    @NotNull RiskLevel riskLevel;
    @NotNull Map<String, Integer> scores;
    @NotNull java.util.List<String> recommendations;
    @NotBlank String mode;
    java.time.OffsetDateTime createdAt;
}

// ReviewTaskStatus.java
public enum ReviewTaskStatus { QUEUED, RUNNING, COMPLETED, FAILED }

// ReviewTaskDTO.java
@Value
@Builder
public class ReviewTaskDTO {
    @NotBlank String taskId;
    @NotNull ReviewTaskStatus status;
    int progress;
    java.time.OffsetDateTime submittedAt;
    java.time.OffsetDateTime completedAt;
}

// ReviewLogDTO.java
@Value
@Builder
public class ReviewLogDTO {
    @NotBlank String taskId;
    @NotNull java.util.List<LogEntry> entries;

    @Value
    @Builder
    public static class LogEntry {
        @NotNull java.time.OffsetDateTime timestamp;
        @NotBlank String stage;
        @NotBlank String message;
        @NotBlank String level;
    }
}

// ReviewAsyncResponseDTO.java
@Value
@Builder
public class ReviewAsyncResponseDTO {
    @NotBlank String taskId;
    @NotNull ReviewTaskStatus status;
}
```

- [ ] **Step 4: 再次运行测试确保通过**

Run: `cd backend && mvn test -Dtest=ReviewDtoValidationTest`
Expected: Tests run: 2, Failures: 0.

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/dto backend/src/test/java/com/acme/review/dto/ReviewDtoValidationTest.java
git commit -m "feat: add review dto definitions"
```

---

### Task 2: 域模型与内存仓库

**Files:**
- Create: `backend/src/test/java/com/acme/review/repository/InMemoryRepositoriesTest.java`
- Create: `backend/src/main/java/com/acme/review/model/ReviewTask.java`
- Create: `backend/src/main/java/com/acme/review/model/ReviewResultRecord.java`
- Create: `backend/src/main/java/com/acme/review/model/ReviewLogEntry.java`
- Create: `backend/src/main/java/com/acme/review/repository/InMemoryTaskRepository.java`
- Create: `backend/src/main/java/com/acme/review/repository/InMemoryResultRepository.java`
- Create: `backend/src/main/java/com/acme/review/repository/InMemoryLogRepository.java`

- [ ] **Step 1: 编写仓库单测**

```java
package com.acme.review.repository;

import com.acme.review.model.ReviewLogEntry;
import com.acme.review.model.ReviewResultRecord;
import com.acme.review.model.ReviewTask;
import com.acme.review.dto.ReviewTaskStatus;
import org.junit.jupiter.api.Test;

import java.time.OffsetDateTime;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class InMemoryRepositoriesTest {

    private final InMemoryTaskRepository taskRepository = new InMemoryTaskRepository();
    private final InMemoryResultRepository resultRepository = new InMemoryResultRepository();
    private final InMemoryLogRepository logRepository = new InMemoryLogRepository();

    @Test
    void shouldStoreAndUpdateTask() {
        ReviewTask task = new ReviewTask("t-1", ReviewTaskStatus.QUEUED, 0,
                OffsetDateTime.now(), null);
        taskRepository.save(task);

        taskRepository.updateStatus("t-1", ReviewTaskStatus.RUNNING, 50, null);
        ReviewTask loaded = taskRepository.findById("t-1").orElseThrow();
        assertThat(loaded.getStatus()).isEqualTo(ReviewTaskStatus.RUNNING);
        assertThat(loaded.getProgress()).isEqualTo(50);
    }

    @Test
    void shouldAppendLogsInOrder() {
        ReviewLogEntry entry = new ReviewLogEntry("t-2", OffsetDateTime.now(), "diff", "start", "INFO");
        logRepository.append(entry);
        List<ReviewLogEntry> entries = logRepository.findByTaskId("t-2");
        assertThat(entries).hasSize(1).first().extracting(ReviewLogEntry::getStage).isEqualTo("diff");
    }

    @Test
    void shouldPersistResult() {
        ReviewResultRecord record = new ReviewResultRecord("t-3", "ok", ReviewResultRecord.RiskLevel.LOW,
                java.util.Map.of(), java.util.List.of("done"), "stub", OffsetDateTime.now());
        resultRepository.save(record);
        assertThat(resultRepository.findByTaskId("t-3")).isPresent();
    }
}
```

- [ ] **Step 2: 运行测试确认失败**

Run: `cd backend && mvn test -Dtest=InMemoryRepositoriesTest`
Expected: 编译失败（类不存在）。

- [ ] **Step 3: 实现模型与仓库**

```java
// ReviewTask.java
package com.acme.review.model;

import com.acme.review.dto.ReviewTaskStatus;
import lombok.AllArgsConstructor;
import lombok.Data;

import java.time.OffsetDateTime;

@Data
@AllArgsConstructor
public class ReviewTask {
    private String taskId;
    private ReviewTaskStatus status;
    private int progress;
    private OffsetDateTime submittedAt;
    private OffsetDateTime completedAt;
}

// ReviewResultRecord.java
@Data
@AllArgsConstructor
public class ReviewResultRecord {
    public enum RiskLevel { LOW, MEDIUM, HIGH, UNKNOWN }
    private String taskId;
    private String summary;
    private RiskLevel riskLevel;
    private java.util.Map<String, Integer> scores;
    private java.util.List<String> recommendations;
    private String mode;
    private OffsetDateTime createdAt;
}

// ReviewLogEntry.java
@Data
@AllArgsConstructor
public class ReviewLogEntry {
    private String taskId;
    private OffsetDateTime timestamp;
    private String stage;
    private String message;
    private String level;
}

// InMemoryTaskRepository.java
package com.acme.review.repository;

import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.model.ReviewTask;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;

public class InMemoryTaskRepository {
    private final Map<String, ReviewTask> tasks = new ConcurrentHashMap<>();

    public void save(ReviewTask task) { tasks.put(task.getTaskId(), task); }

    public Optional<ReviewTask> findById(String taskId) { return Optional.ofNullable(tasks.get(taskId)); }

    public void updateStatus(String taskId, ReviewTaskStatus status, int progress, OffsetDateTime completedAt) {
        tasks.computeIfPresent(taskId, (id, current) -> {
            current.setStatus(status);
            current.setProgress(progress);
            if (completedAt != null) {
                current.setCompletedAt(completedAt);
            }
            return current;
        });
    }
}

// InMemoryResultRepository.java
public class InMemoryResultRepository {
    private final Map<String, ReviewResultRecord> results = new ConcurrentHashMap<>();

    public void save(ReviewResultRecord record) { results.put(record.getTaskId(), record); }

    public Optional<ReviewResultRecord> findByTaskId(String taskId) { return Optional.ofNullable(results.get(taskId)); }
}

// InMemoryLogRepository.java
public class InMemoryLogRepository {
    private final Map<String, java.util.List<ReviewLogEntry>> entries = new ConcurrentHashMap<>();

    public void append(ReviewLogEntry entry) {
        entries.compute(entry.getTaskId(), (id, list) -> {
            java.util.List<ReviewLogEntry> target = list == null ? new java.util.concurrent.CopyOnWriteArrayList<>() : list;
            target.add(entry);
            return target;
        });
    }

    public java.util.List<ReviewLogEntry> findByTaskId(String taskId) {
        return entries.getOrDefault(taskId, java.util.List.of());
    }
}
```

- [ ] **Step 4: 运行测试确保通过**

Run: `cd backend && mvn test -Dtest=InMemoryRepositoriesTest`
Expected: Tests run: 3, Failures: 0.

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/model backend/src/main/java/com/acme/review/repository backend/src/test/java/com/acme/review/repository/InMemoryRepositoriesTest.java
git commit -m "feat: add in-memory repositories"
```

---

### Task 3: PythonAiClient stub 与异常

**Files:**
- Create: `backend/src/test/java/com/acme/review/service/PythonAiClientTest.java`
- Create: `backend/src/main/java/com/acme/review/service/PythonAiClient.java`
- Create: `backend/src/main/java/com/acme/review/service/AiClientException.java`
- Create: `backend/src/test/resources/__fixtures__/review-result.json`

- [ ] **Step 1: 编写客户端单测**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewRequestDTO;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestTemplate;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.ExpectedCount.once;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;

class PythonAiClientTest {

    private final RestTemplate restTemplate = new RestTemplate();
    private final MockRestServiceServer server = MockRestServiceServer.bindTo(restTemplate).build();
    private final PythonAiClient client = new PythonAiClient(restTemplate, "http://python-service");

    @Test
    void shouldCallSyncEndpoint() {
        server.expect(once(), requestTo("http://python-service/ai/review/sync"))
                .andExpect(method(org.springframework.http.HttpMethod.POST))
                .andRespond(withSuccess("{\"taskId\":\"t-1\",\"summary\":\"ok\"}", MediaType.APPLICATION_JSON));

        var response = client.invokeSync(sampleRequest());
        assertThat(response.getTaskId()).isEqualTo("t-1");
    }

    @Test
    void shouldThrowOnServerError() {
        server.expect(requestTo("http://python-service/ai/review/sync"))
                .andRespond(withServerError());

        assertThatThrownBy(() -> client.invokeSync(sampleRequest()))
                .isInstanceOf(AiClientException.class);
    }

    private ReviewRequestDTO sampleRequest() {
        return ReviewRequestDTO.builder()
                .projectId("proj")
                .prNumber("1")
                .diffUrl("url")
                .branch("main")
                .author("alice")
                .mode(ReviewRequestDTO.Mode.SYNC)
                .payload(Map.of())
                .build();
    }
}
```

- [ ] **Step 2: 运行测试确保失败**

Command: `cd backend && mvn test -Dtest=PythonAiClientTest`
Expected: class not found.

- [ ] **Step 3: 实现客户端**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpMethod;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestTemplate;

@Component
@RequiredArgsConstructor
public class PythonAiClient {
    private final RestTemplate restTemplate;
    private final String baseUrl;

    public ReviewResultDTO invokeSync(ReviewRequestDTO request) {
        try {
            ResponseEntity<ReviewResultDTO> response = restTemplate.exchange(
                    baseUrl + "/ai/review/sync",
                    HttpMethod.POST,
                    new HttpEntity<>(request),
                    ReviewResultDTO.class
            );
            return response.getBody();
        } catch (Exception ex) {
            throw new AiClientException("Failed to call Python sync endpoint", ex);
        }
    }

    public void invokeAsync(ReviewRequestDTO request) {
        try {
            restTemplate.postForLocation(baseUrl + "/ai/review/async", request);
        } catch (Exception ex) {
            throw new AiClientException("Failed to call Python async endpoint", ex);
        }
    }
}

// AiClientException.java
package com.acme.review.service;

public class AiClientException extends RuntimeException {
    public AiClientException(String message, Throwable cause) {
        super(message, cause);
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=PythonAiClientTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/service/PythonAiClient.java backend/src/main/java/com/acme/review/service/AiClientException.java backend/src/test/java/com/acme/review/service/PythonAiClientTest.java backend/src/test/resources/__fixtures__/review-result.json
git commit -m "feat: add python ai client stub"
```

---

### Task 4: ReviewService 同步逻辑与降级

**Files:**
- Create: `backend/src/test/java/com/acme/review/service/ReviewServiceTest.java`
- Create: `backend/src/main/java/com/acme/review/service/ReviewService.java`

- [ ] **Step 1: 编写服务单测**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import org.junit.jupiter.api.Test;

import java.time.OffsetDateTime;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class ReviewServiceTest {

    private final PythonAiClient client = mock(PythonAiClient.class);
    private final ReviewService service = new ReviewService(client);

    @Test
    void shouldReturnClientResult() {
        ReviewResultDTO remote = ReviewResultDTO.builder()
                .taskId("server-task")
                .summary("ok")
                .riskLevel(ReviewResultDTO.RiskLevel.MEDIUM)
                .scores(Map.of())
                .recommendations(java.util.List.of())
                .mode("live")
                .createdAt(OffsetDateTime.now())
                .build();
        when(client.invokeSync(sampleRequest())).thenReturn(remote);

        ReviewResultDTO result = service.performSync(sampleRequest());
        assertThat(result.getTaskId()).isEqualTo("server-task");
    }

    @Test
    void shouldFallbackWhenClientFails() {
        when(client.invokeSync(sampleRequest())).thenThrow(new AiClientException("boom", new RuntimeException()));

        ReviewResultDTO fallback = service.performSync(sampleRequest());
        assertThat(fallback.getRiskLevel()).isEqualTo(ReviewResultDTO.RiskLevel.UNKNOWN);
        assertThat(fallback.getSummary()).contains("unavailable");
    }

    private ReviewRequestDTO sampleRequest() {
        return ReviewRequestDTO.builder()
                .projectId("proj")
                .prNumber("1")
                .diffUrl("url")
                .branch("main")
                .author("alice")
                .mode(ReviewRequestDTO.Mode.SYNC)
                .payload(Map.of())
                .build();
    }
}
```

- [ ] **Step 2: 运行测试失败**

`cd backend && mvn test -Dtest=ReviewServiceTest`

- [ ] **Step 3: 实现 ReviewService**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class ReviewService {
    private final PythonAiClient pythonAiClient;

    public ReviewResultDTO performSync(ReviewRequestDTO request) {
        try {
            ReviewResultDTO response = pythonAiClient.invokeSync(request);
            return response.toBuilder()
                    .mode("stub")
                    .build();
        } catch (AiClientException ex) {
            return ReviewResultDTO.builder()
                    .taskId(UUID.randomUUID().toString())
                    .summary("AI service unavailable, fallback to stub result")
                    .riskLevel(ReviewResultDTO.RiskLevel.UNKNOWN)
                    .scores(Map.of())
                    .recommendations(java.util.List.of("retry later"))
                    .mode("stub")
                    .createdAt(OffsetDateTime.now())
                    .build();
        }
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=ReviewServiceTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/service/ReviewService.java backend/src/test/java/com/acme/review/service/ReviewServiceTest.java
git commit -m "feat: add review service with fallback"
```

---

### Task 5: ReviewTaskService（任务/日志管理）

**Files:**
- Create: `backend/src/test/java/com/acme/review/service/ReviewTaskServiceTest.java`
- Create: `backend/src/main/java/com/acme/review/service/ReviewTaskService.java`

- [ ] **Step 1: 编写任务服务测试**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewTaskDTO;
import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.model.ReviewTask;
import com.acme.review.repository.InMemoryLogRepository;
import com.acme.review.repository.InMemoryResultRepository;
import com.acme.review.repository.InMemoryTaskRepository;
import org.junit.jupiter.api.Test;

import java.time.OffsetDateTime;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

class ReviewTaskServiceTest {

    private final InMemoryTaskRepository taskRepository = new InMemoryTaskRepository();
    private final InMemoryResultRepository resultRepository = new InMemoryResultRepository();
    private final InMemoryLogRepository logRepository = new InMemoryLogRepository();
    private final ReviewTaskService service = new ReviewTaskService(taskRepository, resultRepository, logRepository);

    @Test
    void shouldCreateQueuedTask() {
        ReviewTaskDTO dto = service.createTask(sampleRequest());
        assertThat(dto.getStatus()).isEqualTo(ReviewTaskStatus.QUEUED);
        assertThat(taskRepository.findById(dto.getTaskId())).isPresent();
    }

    @Test
    void shouldMarkCompletedAndStoreResult() {
        ReviewTaskDTO task = service.createTask(sampleRequest());
        service.markRunning(task.getTaskId());
        service.completeTask(task.getTaskId(), "summary", ReviewTaskStatus.COMPLETED);

        assertThat(resultRepository.findByTaskId(task.getTaskId())).isPresent();
        assertThat(taskRepository.findById(task.getTaskId()).orElseThrow().getStatus())
                .isEqualTo(ReviewTaskStatus.COMPLETED);
    }

    private ReviewRequestDTO sampleRequest() {
        return ReviewRequestDTO.builder()
                .projectId("proj")
                .prNumber("1")
                .diffUrl("url")
                .branch("main")
                .author("alice")
                .mode(ReviewRequestDTO.Mode.ASYNC)
                .payload(Map.of())
                .build();
    }
}
```

- [ ] **Step 2: 运行失败**

`cd backend && mvn test -Dtest=ReviewTaskServiceTest`

- [ ] **Step 3: 实现 ReviewTaskService**

```java
package com.acme.review.service;

import com.acme.review.dto.ReviewAsyncResponseDTO;
import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import com.acme.review.dto.ReviewTaskDTO;
import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.model.ReviewLogEntry;
import com.acme.review.model.ReviewResultRecord;
import com.acme.review.model.ReviewTask;
import com.acme.review.repository.InMemoryLogRepository;
import com.acme.review.repository.InMemoryResultRepository;
import com.acme.review.repository.InMemoryTaskRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.time.OffsetDateTime;
import java.util.Map;
import java.util.UUID;

@Service
@RequiredArgsConstructor
public class ReviewTaskService {
    private final InMemoryTaskRepository taskRepository;
    private final InMemoryResultRepository resultRepository;
    private final InMemoryLogRepository logRepository;

    public ReviewTaskDTO createTask(ReviewRequestDTO request) {
        String taskId = UUID.randomUUID().toString();
        ReviewTask task = new ReviewTask(taskId, ReviewTaskStatus.QUEUED, 0, OffsetDateTime.now(), null);
        taskRepository.save(task);
        appendLog(taskId, "request", "QUEUED task", "INFO");
        return toDto(task);
    }

    public void markRunning(String taskId) {
        taskRepository.updateStatus(taskId, ReviewTaskStatus.RUNNING, 10, null);
        appendLog(taskId, "executor", "RUNNING", "INFO");
    }

    public void completeTask(String taskId, String summary, ReviewTaskStatus status) {
        taskRepository.updateStatus(taskId, status, 100, OffsetDateTime.now());
        resultRepository.save(new ReviewResultRecord(taskId, summary, ReviewResultRecord.RiskLevel.LOW,
                Map.of("impact", 50), java.util.List.of("add tests"), "stub", OffsetDateTime.now()));
        appendLog(taskId, "executor", status.name(), "INFO");
    }

    public ReviewTaskDTO getTask(String taskId) {
        return taskRepository.findById(taskId).map(this::toDto).orElseThrow();
    }

    public ReviewResultDTO getResult(String taskId) {
        ReviewResultRecord record = resultRepository.findByTaskId(taskId).orElseThrow();
        return ReviewResultDTO.builder()
                .taskId(record.getTaskId())
                .summary(record.getSummary())
                .riskLevel(ReviewResultDTO.RiskLevel.valueOf(record.getRiskLevel().name()))
                .scores(record.getScores())
                .recommendations(record.getRecommendations())
                .mode(record.getMode())
                .createdAt(record.getCreatedAt())
                .build();
    }

    public java.util.List<ReviewLogEntry> getLogs(String taskId) {
        return logRepository.findByTaskId(taskId);
    }

    public void appendLog(String taskId, String stage, String message, String level) {
        logRepository.append(new ReviewLogEntry(taskId, OffsetDateTime.now(), stage, message, level));
    }

    private ReviewTaskDTO toDto(ReviewTask task) {
        return ReviewTaskDTO.builder()
                .taskId(task.getTaskId())
                .status(task.getStatus())
                .progress(task.getProgress())
                .submittedAt(task.getSubmittedAt())
                .completedAt(task.getCompletedAt())
                .build();
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=ReviewTaskServiceTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/service/ReviewTaskService.java backend/src/test/java/com/acme/review/service/ReviewTaskServiceTest.java
git commit -m "feat: add review task service"
```

---

### Task 6: Messaging stub 与 AsyncTaskSimulator

**Files:**
- Create: `backend/src/test/java/com/acme/review/messaging/AsyncTaskSimulatorTest.java`
- Create: `backend/src/main/java/com/acme/review/messaging/InMemoryQueuePublisher.java`
- Create: `backend/src/main/java/com/acme/review/messaging/AsyncTaskSimulator.java`
- Create: `backend/src/main/java/com/acme/review/config/ExecutorConfig.java`

- [ ] **Step 1: 编写模拟器单测**

```java
package com.acme.review.messaging;

import com.acme.review.service.ReviewTaskService;
import org.junit.jupiter.api.Test;

import java.util.concurrent.Executors;
import java.util.concurrent.LinkedBlockingQueue;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.timeout;
import static org.mockito.Mockito.verify;

class AsyncTaskSimulatorTest {

    private final LinkedBlockingQueue<String> queue = new LinkedBlockingQueue<>();
    private final ReviewTaskService taskService = mock(ReviewTaskService.class);

    @Test
    void shouldConsumeTasksAndInvokeService() throws Exception {
        AsyncTaskSimulator simulator = new AsyncTaskSimulator(queue, taskService, Executors.newSingleThreadScheduledExecutor());
        simulator.start();
        queue.put("task-id");

        verify(taskService, timeout(2000)).markRunning("task-id");
    }
}
```

- [ ] **Step 2: 运行失败**

`cd backend && mvn test -Dtest=AsyncTaskSimulatorTest`

- [ ] **Step 3: 实现队列与模拟器**

```java
// ExecutorConfig.java
package com.acme.review.config;

import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.util.concurrent.Executors;
import java.util.concurrent.ScheduledExecutorService;

@Configuration
public class ExecutorConfig {
    @Bean
    public ScheduledExecutorService scheduledExecutorService() {
        return Executors.newScheduledThreadPool(2);
    }
}

// InMemoryQueuePublisher.java
package com.acme.review.messaging;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.concurrent.BlockingQueue;

@Component
@RequiredArgsConstructor
public class InMemoryQueuePublisher {
    private final BlockingQueue<String> queue;

    public void publish(String taskId) {
        queue.offer(taskId);
    }
}

// AsyncTaskSimulator.java
package com.acme.review.messaging;

import com.acme.review.service.ReviewTaskService;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Component;

import java.util.concurrent.BlockingQueue;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.TimeUnit;

@Component
@RequiredArgsConstructor
public class AsyncTaskSimulator {
    private final BlockingQueue<String> queue;
    private final ReviewTaskService reviewTaskService;
    private final ScheduledExecutorService scheduledExecutorService;

    public void start() {
        scheduledExecutorService.scheduleWithFixedDelay(this::poll, 0, 1, TimeUnit.SECONDS);
    }

    private void poll() {
        String taskId = queue.poll();
        if (taskId != null) {
            reviewTaskService.markRunning(taskId);
            scheduledExecutorService.schedule(() -> reviewTaskService.completeTask(taskId, "Simulated result", com.acme.review.dto.ReviewTaskStatus.COMPLETED),
                    2, TimeUnit.SECONDS);
        }
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=AsyncTaskSimulatorTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/config backend/src/main/java/com/acme/review/messaging backend/src/test/java/com/acme/review/messaging/AsyncTaskSimulatorTest.java
git commit -m "feat: add async task simulator"
```

---

### Task 7: ReviewController（同步/异步 API）

**Files:**
- Create: `backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java`
- Create: `backend/src/main/java/com/acme/review/controller/ReviewController.java`

- [ ] **Step 1: 编写 MockMvc 测试**

```java
package com.acme.review.controller;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import com.acme.review.dto.ReviewTaskDTO;
import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.service.ReviewService;
import com.acme.review.service.ReviewTaskService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.OffsetDateTime;
import java.util.Map;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = ReviewController.class)
class ReviewControllerTest {

    @Autowired MockMvc mockMvc;
    @Autowired ObjectMapper objectMapper;

    @MockBean ReviewService reviewService;
    @MockBean ReviewTaskService reviewTaskService;

    @Test
    void shouldHandleSyncRequest() throws Exception {
        when(reviewService.performSync(any())).thenReturn(ReviewResultDTO.builder()
                .taskId("task-1")
                .summary("ok")
                .riskLevel(ReviewResultDTO.RiskLevel.LOW)
                .scores(Map.of())
                .recommendations(java.util.List.of())
                .mode("stub")
                .build());

        mockMvc.perform(post("/api/review/sync")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(sampleRequest(ReviewRequestDTO.Mode.SYNC))))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.taskId").value("task-1"));
    }

    @Test
    void shouldHandleAsyncRequest() throws Exception {
        when(reviewTaskService.createTask(any())).thenReturn(ReviewTaskDTO.builder()
                .taskId("task-2")
                .status(ReviewTaskStatus.QUEUED)
                .progress(0)
                .submittedAt(OffsetDateTime.now())
                .build());

        mockMvc.perform(post("/api/review/async")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(sampleRequest(ReviewRequestDTO.Mode.ASYNC))))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.taskId").value("task-2"));
    }

    private ReviewRequestDTO sampleRequest(ReviewRequestDTO.Mode mode) {
        return ReviewRequestDTO.builder()
                .projectId("proj")
                .prNumber("1")
                .diffUrl("url")
                .branch("main")
                .author("alice")
                .mode(mode)
                .payload(Map.of())
                .build();
    }
}
```

- [ ] **Step 2: 运行失败**

`cd backend && mvn test -Dtest=ReviewControllerTest`

- [ ] **Step 3: 实现 ReviewController**

```java
package com.acme.review.controller;

import com.acme.review.dto.ReviewAsyncResponseDTO;
import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewResultDTO;
import com.acme.review.service.ReviewService;
import com.acme.review.service.ReviewTaskService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/review")
@RequiredArgsConstructor
public class ReviewController {
    private final ReviewService reviewService;
    private final ReviewTaskService reviewTaskService;

    @PostMapping("/sync")
    public ReviewResultDTO sync(@Valid @RequestBody ReviewRequestDTO request) {
        return reviewService.performSync(request);
    }

    @PostMapping("/async")
    public ResponseEntity<ReviewAsyncResponseDTO> async(@Valid @RequestBody ReviewRequestDTO request) {
        var task = reviewTaskService.createTask(request);
        ReviewAsyncResponseDTO response = ReviewAsyncResponseDTO.builder()
                .taskId(task.getTaskId())
                .status(task.getStatus())
                .build();
        return ResponseEntity.status(HttpStatus.ACCEPTED).body(response);
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=ReviewControllerTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/controller/ReviewController.java backend/src/test/java/com/acme/review/controller/ReviewControllerTest.java
git commit -m "feat: add review controller"
```

---

### Task 8: Task/Log/Result 查询接口

**Files:**
- Create: `backend/src/test/java/com/acme/review/controller/ReviewTaskControllerTest.java`
- Create: `backend/src/main/java/com/acme/review/controller/ReviewTaskController.java`

- [ ] **Step 1: 写测试**

```java
package com.acme.review.controller;

import com.acme.review.dto.ReviewResultDTO;
import com.acme.review.dto.ReviewTaskDTO;
import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.model.ReviewLogEntry;
import com.acme.review.service.ReviewTaskService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = ReviewTaskController.class)
class ReviewTaskControllerTest {

    @Autowired MockMvc mockMvc;
    @MockBean ReviewTaskService taskService;

    @Test
    void shouldReturnTask() throws Exception {
        when(taskService.getTask("id")).thenReturn(ReviewTaskDTO.builder()
                .taskId("id")
                .status(ReviewTaskStatus.RUNNING)
                .progress(50)
                .submittedAt(OffsetDateTime.now())
                .build());

        mockMvc.perform(get("/api/tasks/id"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.taskId").value("id"));
    }

    @Test
    void shouldReturnLogsAndResult() throws Exception {
        when(taskService.getLogs("id")).thenReturn(List.of(new ReviewLogEntry("id", OffsetDateTime.now(), "diff", "start", "INFO")));
        when(taskService.getResult("id")).thenReturn(ReviewResultDTO.builder()
                .taskId("id")
                .summary("ok")
                .riskLevel(ReviewResultDTO.RiskLevel.LOW)
                .scores(Map.of())
                .recommendations(List.of())
                .mode("stub")
                .build());

        mockMvc.perform(get("/api/logs/id"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].stage").value("diff"));

        mockMvc.perform(get("/api/results/id").accept(MediaType.APPLICATION_JSON))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.summary").value("ok"));
    }
}
```

- [ ] **Step 2: 运行失败**

`cd backend && mvn test -Dtest=ReviewTaskControllerTest`

- [ ] **Step 3: 实现控制器**

```java
package com.acme.review.controller;

import com.acme.review.dto.ReviewResultDTO;
import com.acme.review.dto.ReviewTaskDTO;
import com.acme.review.model.ReviewLogEntry;
import com.acme.review.service.ReviewTaskService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api")
@RequiredArgsConstructor
public class ReviewTaskController {
    private final ReviewTaskService reviewTaskService;

    @GetMapping("/tasks/{taskId}")
    public ReviewTaskDTO getTask(@PathVariable String taskId) {
        return reviewTaskService.getTask(taskId);
    }

    @GetMapping("/logs/{taskId}")
    public List<ReviewLogEntry> getLogs(@PathVariable String taskId) {
        return reviewTaskService.getLogs(taskId);
    }

    @GetMapping("/results/{taskId}")
    public ReviewResultDTO getResult(@PathVariable String taskId) {
        return reviewTaskService.getResult(taskId);
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=ReviewTaskControllerTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/controller/ReviewTaskController.java backend/src/test/java/com/acme/review/controller/ReviewTaskControllerTest.java
git commit -m "feat: add task/log/result endpoints"
```

---

### Task 9: Handoff & Python 回调入口

**Files:**
- Create: `backend/src/test/java/com/acme/review/controller/ReviewHandoffControllerTest.java`
- Create: `backend/src/main/java/com/acme/review/controller/ReviewHandoffController.java`
- Create: `backend/src/main/java/com/acme/review/service/ReviewHandoffService.java`

- [ ] **Step 1: 写 handoff 测试**

```java
package com.acme.review.controller;

import com.acme.review.service.ReviewHandoffService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;

import java.util.Map;

import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(controllers = ReviewHandoffController.class)
class ReviewHandoffControllerTest {

    @Autowired MockMvc mockMvc;
    @Autowired ObjectMapper mapper;

    @MockBean ReviewHandoffService handoffService;

    @Test
    void shouldAcceptPythonResult() throws Exception {
        mockMvc.perform(post("/ai/review/result")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(mapper.writeValueAsString(Map.of("taskId", "id", "summary", "done"))))
                .andExpect(status().isAccepted());
        verify(handoffService).handleResult(eq("id"), eq("done"));
    }

    @Test
    void shouldTriggerManualHandoff() throws Exception {
        mockMvc.perform(post("/api/handoff/id")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"decision\":\"APPROVED\"}"))
                .andExpect(status().isAccepted());
        verify(handoffService).handleManualDecision("id", "APPROVED");
    }
}
```

- [ ] **Step 2: 运行失败**

`cd backend && mvn test -Dtest=ReviewHandoffControllerTest`

- [ ] **Step 3: 实现 handoff service/controller**

```java
// ReviewHandoffService.java
package com.acme.review.service;

import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

@Service
@RequiredArgsConstructor
public class ReviewHandoffService {
    private final ReviewTaskService reviewTaskService;

    public void handleResult(String taskId, String summary) {
        reviewTaskService.completeTask(taskId, summary, com.acme.review.dto.ReviewTaskStatus.COMPLETED);
    }

    public void handleManualDecision(String taskId, String decision) {
        reviewTaskService.appendLog(taskId, "handoff", "Decision: " + decision, "INFO");
    }
}

// ReviewHandoffController.java
package com.acme.review.controller;

import com.acme.review.service.ReviewHandoffService;
import jakarta.validation.constraints.NotBlank;
import lombok.Data;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
public class ReviewHandoffController {
    private final ReviewHandoffService reviewHandoffService;

    @PostMapping("/ai/review/result")
    public ResponseEntity<Void> handleResult(@RequestBody ResultPayload payload) {
        reviewHandoffService.handleResult(payload.getTaskId(), payload.getSummary());
        return ResponseEntity.accepted().build();
    }

    @PostMapping("/api/handoff/{taskId}")
    public ResponseEntity<Void> manual(@PathVariable String taskId, @RequestBody DecisionPayload payload) {
        reviewHandoffService.handleManualDecision(taskId, payload.getDecision());
        return ResponseEntity.accepted().build();
    }

    @Data
    public static class ResultPayload {
        @NotBlank private String taskId;
        @NotBlank private String summary;
    }

    @Data
    public static class DecisionPayload {
        @NotBlank private String decision;
    }
}
```

- [ ] **Step 4: 运行测试通过**

`cd backend && mvn test -Dtest=ReviewHandoffControllerTest`

- [ ] **Step 5: 提交**

```bash
git add backend/src/main/java/com/acme/review/controller/ReviewHandoffController.java backend/src/main/java/com/acme/review/service/ReviewHandoffService.java backend/src/test/java/com/acme/review/controller/ReviewHandoffControllerTest.java
git commit -m "feat: add handoff endpoints"
```

---

### Task 10: 集成测试确保异步链路

**Files:**
- Create: `backend/src/test/java/com/acme/review/integration/AsyncFlowIntegrationTest.java`
- Modify: `backend/src/main/java/com/acme/review/ReviewBackendApplication.java`（确保扫描组件）

- [ ] **Step 1: 编写集成测试**

```java
package com.acme.review.integration;

import com.acme.review.dto.ReviewRequestDTO;
import com.acme.review.dto.ReviewTaskStatus;
import com.acme.review.messaging.AsyncTaskSimulator;
import com.acme.review.messaging.InMemoryQueuePublisher;
import com.acme.review.service.ReviewTaskService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest
class AsyncFlowIntegrationTest {

    @Autowired ReviewTaskService reviewTaskService;
    @Autowired InMemoryQueuePublisher publisher;
    @Autowired AsyncTaskSimulator simulator;

    @BeforeEach
    void startSimulator() {
        simulator.start();
    }

    @Test
    void shouldCompleteTaskAfterPublishing() throws Exception {
        var task = reviewTaskService.createTask(sampleRequest());
        publisher.publish(task.getTaskId());
        Thread.sleep(3500);
        assertThat(reviewTaskService.getTask(task.getTaskId()).getStatus())
                .isEqualTo(ReviewTaskStatus.COMPLETED);
    }

    private ReviewRequestDTO sampleRequest() {
        return ReviewRequestDTO.builder()
                .projectId("proj")
                .prNumber("1")
                .diffUrl("url")
                .branch("main")
                .author("alice")
                .mode(ReviewRequestDTO.Mode.ASYNC)
                .payload(Map.of())
                .build();
    }
}
```

- [ ] **Step 2: 运行测试（期望通过）**

`cd backend && mvn test -Dtest=AsyncFlowIntegrationTest`

- [ ] **Step 3: 若需调整 ReviewBackendApplication**

```java
package com.acme.review;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class ReviewBackendApplication {
    public static void main(String[] args) {
        SpringApplication.run(ReviewBackendApplication.class, args);
    }
}
```

（确保主类存在并在 `pom.xml` 已配置。）

- [ ] **Step 4: 运行全量测试**

`cd backend && mvn test`
Expected: 所有测试通过。

- [ ] **Step 5: 提交**

```bash
git add backend/src/test/java/com/acme/review/integration/AsyncFlowIntegrationTest.java backend/src/main/java/com/acme/review/ReviewBackendApplication.java
git commit -m "test: cover async flow integration"
```

---

## Self-Review
1. **Spec Coverage**：任务 1-4 覆盖 DTO、同步服务与 Python stub；任务 5-6 处理异步任务/队列；任务 7-9 对应所有 controller 与 handoff；任务 10 保障异步链路集成测试，满足设计文档章节 2-6 要求。
2. **Placeholder Scan**：无 TODO/TBD；每个步骤含具体代码/命令。
3. **Type Consistency**：`ReviewTaskStatus`、`ReviewResultDTO` 在所有任务保持统一命名；控制器路径与设计一致。
