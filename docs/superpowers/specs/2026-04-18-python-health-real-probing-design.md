# Python 健康检查真实探活设计（P0-3）

## 1. 背景与目标

当前 `GET /ai/health` 仅返回配置回显与固定 `UP`，未执行真实依赖连通性探测（`D:/Pro/.worktrees/python-ai/python/app/routers/health.py:13`）。

本轮目标是将健康检查升级为真实探活，并满足以下已确认约束：

1. 组件范围：`mysql / redis / kafka / rabbitmq / minio / vector / llm` 七项全量覆盖。
2. 状态语义：任一必检依赖失败时，接口返回 `503`。
3. 返回结构：新增顶层 `overall` 字段。
4. LLM：必须真实 HTTP 探测，不仅做配置校验。
5. MQ 特例：当 `MQ_BACKEND=inmemory` 时，`kafka` 与 `rabbitmq` 均标记 `SKIPPED`，且不影响总体健康。
6. 超时：每项探测统一超时 3 秒。

## 2. 范围与非目标

### 2.1 本轮范围
- 改造 `health` 路由为真实探测。
- 更新健康响应 schema 支持 `overall` 与 `SKIPPED`。
- 增加健康路由测试，覆盖核心成功/失败路径与 MQ 跳过语义。

### 2.2 非目标
- 不引入新的健康检查框架或中间件。
- 不重构为独立 health service 模块（本轮保持单文件内私有函数拆分）。
- 不实现复杂分级降级策略（仅实现 `UP/DOWN/SKIPPED` + `overall`）。

## 3. 方案与选型

### 备选方案
- 方案 A：在 `health.py` 内串行探测 + 统一聚合（推荐）
- 方案 B：抽离 `health_service.py` 并发探测
- 方案 C：改造为框架化 health 插件机制

### 选型结论
采用方案 A。理由：
- 改动最小，贴近当前代码组织。
- 能快速满足 P0 的“真实探活”验收标准。
- 避免在 P0 阶段引入额外结构复杂度。

## 4. 详细设计

## 4.1 响应模型变更

文件：`D:/Pro/.worktrees/python-ai/python/schemas/result.py`

1. `HealthComponent.status` 扩展语义：`UP | DOWN | SKIPPED`。
2. `HealthStatus` 新增字段：
   - `overall: str`（`UP | DEGRADED | DOWN`）
3. 本轮 `overall` 实际输出：
   - `UP`：所有组件均 `UP` 或 `SKIPPED`
   - `DOWN`：任一必检组件 `DOWN`
   - `DEGRADED` 仅保留模型兼容位，不主动产出

## 4.2 路由与探测函数设计

文件：`D:/Pro/.worktrees/python-ai/python/app/routers/health.py`

保留单入口 `GET /ai/health`，将探测拆分为私有函数（同文件）：

- `_check_mysql(settings) -> HealthComponent`
- `_check_redis(settings) -> HealthComponent`
- `_check_kafka(settings) -> HealthComponent`
- `_check_rabbitmq(settings) -> HealthComponent`
- `_check_minio(settings) -> HealthComponent`
- `_check_vector(settings) -> HealthComponent`
- `_check_llm(settings) -> HealthComponent`
- `_compute_overall(components) -> str`

统一规则：
- 探测超时 3s。
- 发生异常返回 `DOWN`，`detail` 写错误摘要。
- 不在 `detail` 输出敏感信息（如 API key、完整连接串口令部分）。

## 4.3 各依赖探测实现

### MySQL
- 复用 `repositories/db.py:get_engine(settings)`
- 执行 `SELECT 1` 判断连通性。

### Redis
- 复用 `repositories/db.py:get_redis_client(settings)`
- 调用 `PING`。

### Kafka
- 仅当 `settings.mq_backend == "kafka"` 执行真实探测。
- 其他场景返回 `SKIPPED`。
- 探测方式：`kafka.KafkaProducer(..., request_timeout_ms=3000)` + `bootstrap_connected()`。

### RabbitMQ
- 仅当 `settings.mq_backend == "rabbitmq"` 执行真实探测。
- 其他场景返回 `SKIPPED`。
- 探测方式：`aio_pika.connect_robust(settings.rabbitmq_url, timeout=3)`，连接后立即关闭。

### MinIO
- 复用 `repositories/db.py:get_minio_client(settings)`。
- 调用 `bucket_exists(settings.minio_bucket)` 或轻量列举接口验证连接。

### Vector（pgvector）
- 复用 `repositories/db.py:get_pgvector_engine(settings)`。
- 执行 `SELECT 1`。

### LLM
- 使用 `httpx` 发真实 HTTP 探测（超时 3s）：
  1) 优先 `GET {llm_api_base}/models`
  2) 失败时尝试 `GET {llm_api_base}/`
- 两次均失败则 `DOWN`。

## 4.4 overall 与 HTTP 状态

1. 聚合 `mysql/redis/minio/vector/llm` 为必检项；MQ 仅当前激活 backend 为必检。
2. 若任一必检项 `DOWN`：
   - `overall = "DOWN"`
   - HTTP 503
3. 否则：
   - `overall = "UP"`
   - HTTP 200

## 4.5 可审计性与安全

- `detail` 保留可排障信息（错误类型、超时、连接失败摘要），但对密钥做脱敏或不输出。
- 结果结构稳定，便于 Java/前端消费与监控接入。

## 5. 测试设计

新增测试文件：
- `D:/Pro/.worktrees/python-ai/python/tests/app/test_health_route.py`

核心用例：
1. 全部探测成功 -> HTTP 200，`overall=UP`
2. mysql 探测失败 -> HTTP 503，`overall=DOWN`，`mysql.status=DOWN`
3. `MQ_BACKEND=inmemory` -> `kafka/rabbitmq` 均为 `SKIPPED`，若其余成功则 HTTP 200
4. llm 探测失败 -> HTTP 503，`llm.status=DOWN`
5. `detail` 不暴露敏感信息（不含 API key 明文）

建议验证命令：
- `uv run pytest tests/app/test_health_route.py -q`
- `uv run pytest tests/app -q`

## 6. 验收标准

满足以下条件视为 P0-3 完成：

1. `/ai/health` 不再固定 `UP`，而是执行真实依赖探测。
2. 返回体包含 `overall` 与七项组件状态。
3. 任一必检依赖失败时返回 503。
4. `MQ_BACKEND=inmemory` 时，`kafka/rabbitmq` 为 `SKIPPED` 且不导致失败。
5. 测试覆盖通过，且关键失败路径可复现。

## 7. 风险与回滚

### 风险
- 串行探测在多依赖异常时响应时间可能升高（最坏接近多项超时累加）。
- LLM 探测对外部网络依赖强，可能受网络波动影响。

### 回滚
- 可回滚到旧版配置回显实现（仅用于紧急恢复，不建议长期使用）。
- 回滚不涉及数据结构迁移，仅路由逻辑与 schema 回退。

---

本设计聚焦 P0-3 最小可用闭环：用最小改动实现可判定、可排障、可联动上游状态码的真实健康检查。