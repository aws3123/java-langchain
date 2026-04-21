# 生产版单机 Docker Compose 设计（2026-04-17）

## 1. 目标与边界

### 1.1 目标
在**单机服务器**上通过一套 `docker-compose` 完成 AI Code Review Sentinel 的生产部署（HTTP 访问），满足以下条件：
- 前端由 Nginx 托管并统一对外入口。
- 后端 Spring Boot 与 Python AI 服务完成同步链路联通。
- RabbitMQ 作为异步消息中间件，并启动独立 Python consumer 容器。
- MySQL / Redis / MinIO / VectorDB / RabbitMQ 全部持久化。

### 1.2 已确认约束
- 部署形态：单机一套 `docker-compose`。
- 协议：HTTP（暂不启用 HTTPS）。
- MQ 选型：RabbitMQ。
- 前端部署方式：Nginx 静态托管。
- 异步消费：启用独立 Python consumer 容器。
- 数据持久化：全部核心数据服务启用宿主机持久化卷。

### 1.3 非目标
- 本设计不包含 Kubernetes 编排。
- 本设计不包含多机高可用（HA）或跨可用区容灾。
- 本设计不涉及业务代码改造（仅部署编排与运行约束）。

---

## 2. 服务拓扑设计（方案 A）

### 2.1 服务清单（9 个）
1. `frontend-nginx`
2. `review-backend`
3. `python-ai`
4. `python-consumer`
5. `mysql`
6. `redis`
7. `rabbitmq`
8. `minio`
9. `vector-db`（PostgreSQL + pgvector）

### 2.2 端口策略
- 对外暴露：
  - `80`（frontend-nginx）
  - `15672`（RabbitMQ 管理台，可按需限制来源）
  - `9001`（MinIO Console，可按需限制来源）
- 内部访问（同网络容器间通信）：
  - backend: `8080`
  - python-ai: `8000`
  - mysql: `3306`
  - redis: `6379`
  - rabbitmq: `5672`
  - minio: `9000`
  - vector-db: `5432`

> 原则：除必要管理端口外，数据服务端口不对公网暴露。

### 2.3 网络与卷
- 单一网络：`app-net`（bridge）。
- 命名卷（全部持久化）：
  - `mysql_data`
  - `redis_data`
  - `rabbitmq_data`
  - `minio_data`
  - `vector_data`

---

## 3. 容器职责与关键依赖

### 3.1 frontend-nginx
- 职责：
  - 托管前端静态文件。
  - 反向代理 `/api/*` 至 `review-backend:8080`。
- 关键点：
  - 前端使用相对 API 基址（如 `/api`），避免跨域复杂度。

### 3.2 review-backend
- 职责：
  - 对外 API 入口。
  - 同步调用 Python AI。
  - 异步任务写入 RabbitMQ（部署层面预留并启用）。
- 关键依赖：`mysql`、`redis`、`rabbitmq`、`python-ai`。
- 说明：当前代码中异步发送链路仍需业务实现补齐；本部署提供运行环境与依赖连通基础。

### 3.3 python-ai
- 职责：
  - 提供 `/ai/review/sync|async|tasks|logs|handoff|health` 等接口。
  - 承载图执行与结果存取。
- 关键依赖：`mysql`、`redis`、`rabbitmq`、`minio`、`vector-db`。

### 3.4 python-consumer
- 职责：
  - 独立消费 RabbitMQ 队列并驱动异步处理。
- 关键依赖：
  - `python-ai` 共用相同 Python 代码与配置。
  - 与 `rabbitmq` 联通，必要时写回 MySQL/Redis/MinIO。

### 3.5 数据服务
- `mysql`：业务主数据。
- `redis`：缓存与状态加速。
- `rabbitmq`：异步队列。
- `minio`：报告/附件对象存储。
- `vector-db`：向量检索存储（pgvector）。

---

## 4. 环境变量与配置管理

### 4.1 配置文件分层
- `docker-compose.prod.yml`：编排与依赖关系。
- `.env.prod`：生产敏感配置（不入库）。
- `nginx.conf`：前端与 API 反向代理规则。

### 4.2 后端关键变量
- `SPRING_PROFILES_ACTIVE=prod`
- `DB_URL` / `DB_USERNAME` / `DB_PASSWORD`
- `REDIS_HOST=redis` / `REDIS_PORT=6379`
- `MQ_BINDER=rabbit`
- `RABBITMQ_HOST=rabbitmq` / `RABBITMQ_PORT=5672`
- `PYTHON_BASE_URL=http://python-ai:8000`
- `API_KEY` / `CALLBACK_TOKEN`

### 4.3 Python 关键变量
- `APP_ENV=prod`
- `PERSISTENCE_BACKEND=sql`
- `MQ_BACKEND=rabbitmq`
- `MYSQL_URL=mysql://<user>:<pass>@mysql:3306/review`
- `REDIS_URL=redis://redis:6379/0`
- `RABBITMQ_URL=amqp://<user>:<pass>@rabbitmq:5672/`
- `MINIO_ENDPOINT=http://minio:9000`
- `VECTOR_DB_URL=postgresql://<user>:<pass>@vector-db:5432/vector`
- `LLM_API_BASE` / `LLM_API_KEY`

### 4.4 前端关键变量
- `VITE_API_BASE_URL=/api`
- `VITE_API_KEY`（若前端直接传 API Key）
- `VITE_API_KEY_HEADER=X-API-Key`

---

## 5. 启动顺序与健康检查

### 5.1 健康检查策略
- `mysql`：`mysqladmin ping`
- `redis`：`redis-cli ping`
- `rabbitmq`：`rabbitmq-diagnostics ping`
- `minio`：`/minio/health/live`
- `vector-db`：`pg_isready`
- `python-ai`：`GET /ai/health`
- `review-backend`：`GET /actuator/health`
- `frontend-nginx`：`GET /`

### 5.2 启动依赖
使用 `depends_on.condition=service_healthy`：
- `review-backend` 依赖 `mysql`、`redis`、`rabbitmq`、`python-ai`。
- `python-ai` 依赖 `mysql`、`redis`、`rabbitmq`、`minio`、`vector-db`。
- `python-consumer` 依赖 `rabbitmq`、`python-ai`。
- `frontend-nginx` 依赖 `review-backend`（至少容器就绪）。

---

## 6. 上线、回滚与验收

### 6.1 上线步骤
1. 准备部署目录（compose / env / nginx 配置 / 前端构建产物或镜像上下文）。
2. 执行：
   - `docker compose --env-file .env.prod -f docker-compose.prod.yml up -d --build`
3. 检查：
   - `docker compose ps` 全部服务达到 `Up` + 健康状态。
   - `http://<server-ip>/` 可访问前端。
   - `http://<server-ip>/api/actuator/health` 返回健康信息。

### 6.2 回滚策略
- 镜像回滚：保留上一个镜像 tag，回切 tag 后 `up -d`。
- 配置回滚：保留 `.env.prod.bak` 与 compose 备份。
- 数据回滚：依赖 MySQL/MinIO/VectorDB 备份策略。
- 运行降级：异步故障时优先走同步链路。

### 6.3 验收清单
1. 前端可提交任务。
2. sync 流程可返回结果。
3. async 流程可入队并被 consumer 消费，任务状态可查询。
4. handoff 流程可查询与提交。
5. traceId 在前后端日志可关联。
6. 容器重启后核心数据仍保留。

---

## 7. 风险与注意事项

1. **代码现状风险**：后端异步发送逻辑当前尚未完全落地，本部署仅确保异步基础设施就绪。
2. **健康检查语义风险**：Python `health` 当前更偏配置回显，建议后续补真实依赖探测。
3. **默认配置不一致风险**：需对齐 Python `.env` 示例与 compose 中 Redis/Vector 端口，避免环境漂移。
4. **单机资源风险**：全量 9 服务同机运行，需评估 CPU/内存/磁盘与 IOPS。

---

## 8. 产物约定（实施阶段）

实施时建议产出以下文件：
- `deploy/docker-compose.prod.yml`
- `deploy/.env.prod.example`
- `deploy/nginx/nginx.conf`
- （可选）`deploy/README.md`（启动、排障、回滚手册）

本设计已锁定为“单机全量生产 compose（HTTP + RabbitMQ + 全持久化 + 前端 Nginx + 独立 consumer）”方案，可直接进入实现计划阶段。
