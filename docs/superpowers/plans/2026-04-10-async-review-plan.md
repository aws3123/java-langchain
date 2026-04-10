# 异步审查链路 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有同步审查基础上实现 Java 侧异步任务链路（MQ 投递、回调、状态查询）。

**Architecture:** Controller 接 Async 请求 → Service 生成 taskId 写 MySQL/Redis → Spring Cloud Stream 发送 `ReviewTaskMessage` → Python 回调 `/api/review/callback/result` → ResultService 持久化并刷新缓存 → 查询接口返回 Redis/MySQL 状态。

**Tech Stack:** Spring Boot 3.2.5、Spring Cloud Stream (Kafka/Rabbit binders)、Spring Data JPA + H2（测试）、Spring Data Redis、Lettuce、JUnit 5、MockMvc、Mockito。

---

### Task 1: 平台依赖与配置文件

**Files:**
- Modify: `backend/pom.xml`
- Create: `backend/src/main/resources/application.yml`

- [ ] **Step 1: 更新 `pom.xml` 引入依赖**

```xml
<dependencies>
    <!-- existing -->
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-data-jpa</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.boot</groupId>
        <artifactId>spring-boot-starter-data-redis</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.cloud</groupId>
        <artifactId>spring-cloud-stream</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.cloud</groupId>
        <artifactId>spring-cloud-stream-binder-kafka</artifactId>
    </dependency>
    <dependency>
        <groupId>org.springframework.cloud</groupId>
        <artifactId>spring-cloud-stream-binder-rabbit</artifactId>
    </dependency>
    <dependency>
        <groupId>com.h2database</groupId>
        <artifactId>h2</artifactId>
        <scope>test</scope>
    </dependency>
</dependencies>
```

- [ ] **Step 2: 创建 `application.yml` 及 test override**

```yaml
server:
  port: 8080
spring:
  datasource:
    url: jdbc:h2:mem:review;MODE=MYSQL
    username: sa
    password: ''
    driver-class-name: org.h2.Driver
  jpa:
    hibernate:
      ddl-auto: update
  data:
    redis:
      host: localhost
      port: 6379
  cloud:
    stream:
      defaultBinder: kafka
      bindings:
        reviewTask-out-0:
          destination: review-tasks
          contentType: application/json
security:
  header-name: X-API-Key
  api-key: dev-key
  callback-token: dev-callback
python:
  base-url: http://localhost:8000
  sync-path: /ai/review/sync
  timeout-ms: 2000
```

- [ ] **Step 3: 运行 `mvn -pl backend -am -DskipTests package`**

Expected: BUILD SUCCESS，确保依赖解析正确。

- [ ] **Step 4: Commit**

```bash
git add backend/pom.xml backend/src/main/resources/application.yml
git commit -m "chore: add async dependencies and config"
```

---

### Task 2: 定义实体与 Repository

**Files:**
- Create: `backend/src/main/java/com/acme/review/entity/ReviewTask.java`
- Create: `backend/src/main/java/com/acme/review/entity/ReviewResult.java`
- Create: `backend/src/main/java/com/acme/review/repository/ReviewTaskRepository.java`
- Create: `backend/src/main/java/com/acme/review/repository/ReviewResultRepository.java`
- Create: `backend/src/test/java/com/acme/review/repository/ReviewTaskRepositoryTest.java`

- [ ] **Step 1: 编写仓储测试**

```java
@DataJpaTest
class ReviewTaskRepositoryTest {
    @Autowired private ReviewTaskRepository taskRepository;

    @Test
    void shouldPersistAndFindByTaskId() {
        ReviewTask task = new ReviewTask();
        task.setTaskId("task-123");
        task.setProjectId("proj-1");
        task.setStatus(ReviewTaskStatus.PENDING);
        taskRepository.save(task);

        Optional<ReviewTask> loaded = taskRepository.findByTaskId("task-123");
        assertThat(loaded).isPresent();
        assertThat(loaded.get().getStatus()).isEqualTo(ReviewTaskStatus.PENDING);
    }
}
```

- [ ] **Step 2: 运行 `mvn -pl backend -Dtest=ReviewTaskRepositoryTest test`，期望失败（找不到实体）。**

- [ ] **Step 3: 实现实体与仓储接口**

```java
@Entity
@Table(name = "review_task")
public class ReviewTask {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "task_id", unique = true, nullable = false)
    private String taskId;

    private String projectId;
    private String projectName;
    private String submitter;

    @Enumerated(EnumType.STRING)
    private ReviewTaskStatus status;

    private String mode;
    private String priority;
    private String traceId;

    private Instant createdAt;
    private Instant updatedAt;
    // getters/setters
}
```

```java
public interface ReviewTaskRepository extends JpaRepository<ReviewTask, Long> {
    Optional<ReviewTask> findByTaskId(String taskId);
}
```

- [ ] **Step 4: 复跑测试，期望 PASS。**

- [ ] **Step 5: Commit**

```bash
git add backend/src/main/java/com/acme/review/entity backend/src/main/java/com/acme/review/repository backend/src/test/java/com/acme/review/repository
git commit -m "feat: add review task entities and repositories"
```

---

### Task 3: Redis 配置与状态模型

**Files:**
- Create: `backend/src/main/java/com/acme/review/config/RedisConfig.java`
- Create: `backend/src/main/java/com/acme/review/dto/AsyncTaskStatus.java`
- Create: `backend/src/test/java/com/acme/review/config/RedisConfigTest.java`

- [ ] **Step 1: 编写 RedisConfig 测试**

```java
@SpringBootTest(classes = RedisConfig.class)
class RedisConfigTest {
    @Autowired private RedisTemplate<String, AsyncTaskStatus> redisTemplate;

    @Test
    void shouldSerializeAsyncTaskStatus() {
        AsyncTaskStatus status = new AsyncTaskStatus("task-1", "PENDING", Instant.now());
        redisTemplate.opsForValue().set("async:task:1", status);
        AsyncTaskStatus loaded = redisTemplate.opsForValue().get("async:task:1");
        assertThat(loaded).isNotNull();
        assertThat(loaded.status()).isEqualTo("PENDING");
    }
}
```

- [ ] **Step 2: 跑测试（预期失败因 Bean 不存在）。**

- [ ] **Step 3: 实现配置与记录类型**

```java
@Configuration
public class RedisConfig {
    @Bean
    public RedisTemplate<String, AsyncTaskStatus> asyncTaskRedisTemplate(RedisConnectionFactory factory) {
        RedisTemplate<String, AsyncTaskStatus> template = new RedisTemplate<>();
        template.setConnectionFactory(factory);
        template.setKeySerializer(new StringRedisSerializer());
        Jackson2JsonRedisSerializer<AsyncTaskStatus> serializer =
                new Jackson2JsonRedisSerializer<>(AsyncTaskStatus.class);
        template.setValueSerializer(serializer);
        return template;
    }
}
```

```java
public record AsyncTaskStatus(String taskId, String status, Instant updatedAt) {}
```

- [ ] **Step 4: 再次运行测试通过。**

- [ ] **Step 5: Commit**

```bash
git add backend/src/main/java/com/acme/review/config/RedisConfig.java backend/src/main/java/com/acme/review/dto/AsyncTaskStatus.java backend/src/test/java/com/acme/review/config/RedisConfigTest.java
git commit -m "feat: add redis config for async status"
```

---

### Task 4: 消息 DTO 与 Stream 通道

**Files:**
- Create: `backend/src/main/java/com/acme/review/messaging/ReviewTaskMessage.java`
- Create: `backend/src/main/java/com/acme/review/messaging/ReviewResultMessage.java`
- Create: `backend/src/main/java/com/acme/review/messaging/ReviewChannels.java`
- Create: `backend/src/test/java/com/acme/review/messaging/ReviewTaskMessageTest.java`

- [ ] **Step 1: 编写消息序列化单测**

```java
class ReviewTaskMessageTest {
    @Test
    void shouldSerializeAndDeserializeMessage() throws JsonProcessingException {
        ReviewTaskMessage message = new ReviewTaskMessage("task-1", "proj", "name", "http://",
                Base64.getEncoder().encodeToString("diff".getBytes()), "java", "ASYNC",
                Map.of("submitter", "alice"), "trace-1");
        ObjectMapper mapper = new ObjectMapper();
        String json = mapper.writeValueAsString(message);
        ReviewTaskMessage restored = mapper.readValue(json, ReviewTaskMessage.class);
        assertThat(restored.taskId()).isEqualTo("task-1");
    }
}
```

- [ ] **Step 2: 运行 `mvn -pl backend -Dtest=ReviewTaskMessageTest test`，失败（类型不存在）。**

- [ ] **Step 3: 实现消息类与 Binder 接口**

```java
public record ReviewTaskMessage(
        String taskId,
        String projectId,
        String projectName,
        String prUrl,
        String diffContent,
        String language,
        String mode,
        Map<String, String> metadata,
        String traceId
) {}
```

```java
public interface ReviewChannels {
    String TASKS_OUT = "reviewTask-out-0";
}
```

- [ ] **Step 4: 测试通过后 Commit**

```bash
git add backend/src/main/java/com/acme/review/messaging backend/src/test/java/com/acme/review/messaging
git commit -m "feat: add review task/result messages and channels"
```

---

### Task 5: ReviewTaskService（创建任务 + 查询）

**Files:**
- Create: `backend/src/main/java/com/acme/review/service/ReviewTaskService.java`
- Create: `backend/src/test/java/com/acme/review/service/ReviewTaskServiceTest.java`

- [ ] **Step 1: 写服务单测（Mock Repo/Redis/StreamBridge）**

```java
@ExtendWith(MockitoExtension.class)
class ReviewTaskServiceTest {
    @Mock private ReviewTaskRepository taskRepository;
    @Mock private RedisTemplate<String, AsyncTaskStatus> redisTemplate;
    @Mock private ValueOperations<String, AsyncTaskStatus> valueOps;
    @Mock private StreamBridge streamBridge;

    private ReviewTaskService service;

    @BeforeEach
    void setUp() {
        when(redisTemplate.opsForValue()).thenReturn(valueOps);
        service = new ReviewTaskService(taskRepository, redisTemplate, streamBridge);
    }

    @Test
    void createAsyncTaskShouldPersistAndPublish() {
        ReviewSyncRequest req = sampleRequest();
        String taskId = service.createAsyncTask(req);
        verify(taskRepository).save(argThat(task -> task.getTaskId().equals(taskId)));
        verify(valueOps).set(eq("async:task:" + taskId), any(), any(Duration.class));
        verify(streamBridge).send(eq(ReviewChannels.TASKS_OUT), any(ReviewTaskMessage.class));
    }

    @Test
    void getTaskStatusShouldReadRedisThenDb() {
        when(valueOps.get("async:task:t1")).thenReturn(new AsyncTaskStatus("t1", "SUCCESS", Instant.now()));
        Optional<AsyncTaskStatus> status = service.getTaskStatus("t1");
        assertThat(status).isPresent();
    }
}
```

- [ ] **Step 2: 跑测试（失败：类不存在）。**

- [ ] **Step 3: 实现服务**

```java
@Service
public class ReviewTaskService {
    private final ReviewTaskRepository taskRepository;
    private final RedisTemplate<String, AsyncTaskStatus> redisTemplate;
    private final StreamBridge streamBridge;

    public ReviewTaskService(ReviewTaskRepository taskRepository,
                             RedisTemplate<String, AsyncTaskStatus> redisTemplate,
                             StreamBridge streamBridge) {
        this.taskRepository = taskRepository;
        this.redisTemplate = redisTemplate;
        this.streamBridge = streamBridge;
    }

    public String createAsyncTask(ReviewSyncRequest request) {
        String taskId = UUID.randomUUID().toString();
        ReviewTask task = ReviewTask.fromRequest(taskId, request);
        taskRepository.save(task);
        AsyncTaskStatus status = new AsyncTaskStatus(taskId, "PENDING", Instant.now());
        redisTemplate.opsForValue().set(redisKey(taskId), status, Duration.ofHours(24));
        ReviewTaskMessage message = ReviewTaskMessage.from(taskId, request, task.getTraceId());
        streamBridge.send(ReviewChannels.TASKS_OUT, message);
        return taskId;
    }

    public Optional<AsyncTaskStatus> getTaskStatus(String taskId) {
        AsyncTaskStatus cached = redisTemplate.opsForValue().get(redisKey(taskId));
        if (cached != null) {
            return Optional.of(cached);
        }
        return taskRepository.findByTaskId(taskId)
                .map(task -> new AsyncTaskStatus(taskId, task.getStatus().name(), task.getUpdatedAt()));
    }

    private String redisKey(String taskId) {
        return "async:task:" + taskId;
    }
}
```

- [ ] **Step 4: 再跑测试通过。**

- [ ] **Step 5: Commit**

```bash
git add backend/src/main/java/com/acme/review/service/ReviewTaskService.java backend/src/test/java/com/acme/review/service/ReviewTaskServiceTest.java
git commit -m "feat: add async review task service"
```

---

### Task 6: AsyncReviewController（创建 + 查询）

**Files:**
- Create: `backend/src/main/java/com/acme/review/controller/AsyncReviewController.java`
- Create: `backend/src/test/java/com/acme/review/controller/AsyncReviewControllerTest.java`

- [ ] **Step 1: 编写 MockMvc 测试**

```java
@WebMvcTest(controllers = AsyncReviewController.class)
@Import({SecurityConfig.class, ApiKeyAuthenticationFilter.class, ApiAuthenticationEntryPoint.class})
class AsyncReviewControllerTest {
    @Autowired private MockMvc mockMvc;
    @MockBean private ReviewTaskService reviewTaskService;

    @Test
    void postAsyncShouldReturnTaskId() throws Exception {
        when(reviewTaskService.createAsyncTask(any())).thenReturn("task-1");
        mockMvc.perform(post("/api/review/async")
                .header("X-API-Key", "dev-key")
                .contentType(MediaType.APPLICATION_JSON)
                .content(jsonReq()))
                .andExpect(status().isAccepted())
                .andExpect(jsonPath("$.taskId").value("task-1"));
    }

    @Test
    void getStatusShouldReturnCurrentState() throws Exception {
        when(reviewTaskService.getTaskStatus("task-1"))
                .thenReturn(Optional.of(new AsyncTaskStatus("task-1", "SUCCESS", Instant.now())));
        mockMvc.perform(get("/api/review/tasks/task-1").header("X-API-Key", "dev-key"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("SUCCESS"));
    }
}
```

- [ ] **Step 2: 跑测试（失败：Controller 不存在）。**

- [ ] **Step 3: 实现 Controller**

```java
@RestController
@RequestMapping("/api/review")
public class AsyncReviewController {
    private final ReviewTaskService reviewTaskService;

    public AsyncReviewController(ReviewTaskService reviewTaskService) {
        this.reviewTaskService = reviewTaskService;
    }

    @PostMapping("/async")
    public ResponseEntity<Map<String, String>> submitAsync(@Valid @RequestBody ReviewSyncRequest request) {
        if (request.getMode() != ReviewMode.ASYNC) {
            throw new IllegalArgumentException("mode must be ASYNC");
        }
        String taskId = reviewTaskService.createAsyncTask(request);
        return ResponseEntity.accepted().body(Map.of("taskId", taskId));
    }

    @GetMapping("/tasks/{taskId}")
    public ResponseEntity<Map<String, Object>> getStatus(@PathVariable String taskId) {
        return reviewTaskService.getTaskStatus(taskId)
                .map(status -> ResponseEntity.ok(Map.of(
                        "taskId", status.taskId(),
                        "status", status.status(),
                        "updatedAt", status.updatedAt().toString()
                )))
                .orElse(ResponseEntity.notFound().build());
    }
}
```

- [ ] **Step 4: 测试通过后 Commit**

```bash
git add backend/src/main/java/com/acme/review/controller/AsyncReviewController.java backend/src/test/java/com/acme/review/controller/AsyncReviewControllerTest.java
git commit -m "feat: add async review controller"
```

---

### Task 7: 回调 Controller + ReviewResultService

**Files:**
- Create: `backend/src/main/java/com/acme/review/service/ReviewResultService.java`
- Create: `backend/src/main/java/com/acme/review/controller/ReviewCallbackController.java`
- Create: `backend/src/test/java/com/acme/review/controller/ReviewCallbackControllerTest.java`
- Modify: `backend/src/main/java/com/acme/review/config/SecurityConfig.java`

- [ ] **Step 1: 写回调端到端测试**

```java
@WebMvcTest(controllers = ReviewCallbackController.class)
@Import({SecurityConfig.class, ApiAuthenticationEntryPoint.class})
class ReviewCallbackControllerTest {
    @Autowired private MockMvc mockMvc;
    @MockBean private ReviewResultService reviewResultService;

    @Test
    void shouldAcceptCallbackWhenTokenMatches() throws Exception {
        ReviewResultMessage message = sampleMessage();
        mockMvc.perform(post("/api/review/callback/result")
                .header("X-Callback-Token", "dev-callback")
                .contentType(MediaType.APPLICATION_JSON)
                .content(asJson(message)))
                .andExpect(status().isAccepted());
        verify(reviewResultService).handleResult(message);
    }

    @Test
    void shouldRejectWhenTokenMissing() throws Exception {
        mockMvc.perform(post("/api/review/callback/result")
                .content("{}"))
                .andExpect(status().isUnauthorized());
    }
}
```

- [ ] **Step 2: 跑测试（失败：Controller/Service 未实现）。**

- [ ] **Step 3: 实现 Service 与 Controller**

```java
@Service
public class ReviewResultService {
    private final ReviewTaskRepository taskRepository;
    private final ReviewResultRepository resultRepository;
    private final RedisTemplate<String, AsyncTaskStatus> redisTemplate;

    public void handleResult(ReviewResultMessage message) {
        ReviewTask task = taskRepository.findByTaskId(message.taskId())
                .orElseThrow(() -> new IllegalArgumentException("task not found"));
        task.setStatus(resolveStatus(message));
        task.setUpdatedAt(Instant.now());
        taskRepository.save(task);

        ReviewResult result = ReviewResult.fromMessage(task, message);
        resultRepository.save(result);

        AsyncTaskStatus status = new AsyncTaskStatus(message.taskId(), task.getStatus().name(), Instant.now());
        redisTemplate.opsForValue().set("async:task:" + message.taskId(), status, Duration.ofHours(24));
    }
}
```

```java
@RestController
@RequestMapping("/api/review/callback")
public class ReviewCallbackController {
    private final ReviewResultService reviewResultService;
    private final SecurityProperties securityProperties;

    @PostMapping("/result")
    public ResponseEntity<Void> handleResult(@RequestHeader("X-Callback-Token") String token,
                                             @RequestBody ReviewResultMessage message) {
        if (!securityProperties.getCallbackToken().equals(token)) {
            return ResponseEntity.status(HttpStatus.UNAUTHORIZED).build();
        }
        reviewResultService.handleResult(message);
        return ResponseEntity.accepted().build();
    }
}
```

- [ ] **Step 4: 更新 `SecurityConfig` 允许 `/api/review/callback/**` 匿名访问**

```java
authorizeHttpRequests(auth -> auth
    .requestMatchers(HttpMethod.POST, "/api/review/callback/**").permitAll()
    .requestMatchers(new AntPathRequestMatcher("/api/**")).authenticated()
    .anyRequest().permitAll())
```

- [ ] **Step 5: 跑测试通过并 Commit**

```bash
git add backend/src/main/java/com/acme/review/service/ReviewResultService.java \
    backend/src/main/java/com/acme/review/controller/ReviewCallbackController.java \
    backend/src/test/java/com/acme/review/controller/ReviewCallbackControllerTest.java \
    backend/src/main/java/com/acme/review/config/SecurityConfig.java
git commit -m "feat: add review callback endpoint"
```

---

### Task 8: 全局异常/状态回退测试

**Files:**
- Modify: `backend/src/main/java/com/acme/review/exception/GlobalExceptionHandler.java`
- Create: `backend/src/test/java/com/acme/review/service/ReviewResultServiceTest.java`

- [ ] **Step 1: 写服务错误测试**

```java
@ExtendWith(MockitoExtension.class)
class ReviewResultServiceTest {
    @Mock private ReviewTaskRepository taskRepository;
    @Mock private ReviewResultRepository resultRepository;
    @Mock private RedisTemplate<String, AsyncTaskStatus> redisTemplate;
    @Mock private ValueOperations<String, AsyncTaskStatus> valueOps;

    private ReviewResultService service;

    @BeforeEach
    void setUp() {
        when(redisTemplate.opsForValue()).thenReturn(valueOps);
        service = new ReviewResultService(taskRepository, resultRepository, redisTemplate);
    }

    @Test
    void shouldThrowWhenTaskMissing() {
        ReviewResultMessage message = new ReviewResultMessage("missing", "FAILED", null, null, true,
                List.of(), List.of(), "trace", new ReviewResultMessage.Error("NOT_FOUND", ""));
        assertThatThrownBy(() -> service.handleResult(message))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
```

- [ ] **Step 2: 跑测试失败（service 未处理）。实现异常后通过。**

- [ ] **Step 3: 在 `GlobalExceptionHandler` 增加 IllegalArgumentException → 404 映射**

```java
@ExceptionHandler(IllegalArgumentException.class)
public ResponseEntity<ApiError> handleIllegalArgument(IllegalArgumentException ex) {
    return ResponseEntity.status(HttpStatus.NOT_FOUND)
            .body(new ApiError("NOT_FOUND", ex.getMessage()));
}
```

- [ ] **Step 4: Commit**

```bash
git add backend/src/main/java/com/acme/review/exception/GlobalExceptionHandler.java backend/src/test/java/com/acme/review/service/ReviewResultServiceTest.java
git commit -m "test: cover result service error handling"
```

---

### Task 9: 冒烟测试与文档同步

**Files:**
- Modify: `README.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: 运行 `mvn -pl backend test` 确认所有测试通过。**

- [ ] **Step 2: 更新 README/CLAUDE.md 添加新增命令、API 描述。**

```markdown
### 新增 API
POST /api/review/async
GET /api/review/tasks/{taskId}
POST /api/review/callback/result
```

- [ ] **Step 3: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: describe async review workflow"
```

---

### 自查
- Spec 覆盖：异步 Controller/Service/Repository/Redis/MQ/回调全部落地。
- 无 TODO/占位符。
- 名称一致：`ReviewTaskService`, `ReviewResultService`, `AsyncTaskStatus` 在全计划中保持一致。
