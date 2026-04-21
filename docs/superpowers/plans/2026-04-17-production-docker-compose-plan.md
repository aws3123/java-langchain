# Production Docker Compose（单机 HTTP + RabbitMQ）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在单机服务器上通过 `docker compose` 一次性启动前端、后端、Python AI、Consumer 与全部依赖服务，并完成 sync/async 最小可用联调。

**Architecture:** 新增 `deploy/` 目录承载生产部署资产（compose、env 样例、nginx 配置），新增 frontend/backend Dockerfile 统一镜像构建入口。生产入口为 `frontend-nginx`（80），通过反向代理将 `/api/*` 转发到 `review-backend`，后端再调用 `python-ai`；异步链路使用 RabbitMQ + `python-consumer`。

**Tech Stack:** Docker Compose v2、Nginx、Spring Boot 3.2、FastAPI、MySQL 8、Redis 7、RabbitMQ 3、MinIO、PostgreSQL 16（pgvector 扩展镜像）。

---

## 文件结构与职责

- Create: `deploy/docker-compose.prod.yml` — 生产编排（9 服务、网络、卷、健康检查、依赖顺序）
- Create: `deploy/.env.prod.example` — 生产变量模板（不含真实密钥）
- Create: `deploy/nginx/nginx.conf` — 前端静态托管 + `/api` 反向代理
- Create: `frontend/Dockerfile` — 前端构建与 Nginx 运行镜像
- Create: `backend/Dockerfile` — 后端构建与运行镜像
- Modify: `README.md` — 补充生产部署章节与验收命令
- Modify: `CLAUDE.md` — 补充“生产 compose”命令附录（遵循文档先行约束）

---

### Task 1: 建立部署目录与变量模板

**Files:**
- Create: `deploy/.env.prod.example`
- Create: `deploy/README.md`

- [ ] **Step 1: 创建部署目录结构**

Run: `mkdir -p deploy/nginx`
Expected: 目录 `deploy/` 与 `deploy/nginx/` 存在

- [ ] **Step 2: 写入 `deploy/.env.prod.example`**

```dotenv
# ===== Common =====
TZ=Asia/Shanghai

# ===== Frontend =====
VITE_API_BASE_URL=/api
VITE_API_KEY=replace-me
VITE_API_KEY_HEADER=X-API-Key
VITE_HTTP_TIMEOUT_MS=15000

# ===== Backend =====
SPRING_PROFILES_ACTIVE=prod
API_KEY=replace-me
CALLBACK_TOKEN=replace-me
DB_URL=jdbc:mysql://mysql:3306/review?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC
DB_USERNAME=review
DB_PASSWORD=replace-me
REDIS_HOST=redis
REDIS_PORT=6379
MQ_BINDER=rabbit
RABBITMQ_HOST=rabbitmq
RABBITMQ_PORT=5672
PYTHON_BASE_URL=http://python-ai:8000
PYTHON_SYNC_PATH=/ai/review/sync

# ===== Python AI =====
APP_ENV=prod
APP_HOST=0.0.0.0
APP_PORT=8000
PERSISTENCE_BACKEND=sql
MQ_BACKEND=rabbitmq
MYSQL_URL=mysql://review:replace-me@mysql:3306/review
REDIS_URL=redis://redis:6379/0
RABBITMQ_URL=amqp://review:replace-me@rabbitmq:5672/
MQ_TOPIC=ai.review.tasks
MQ_QUEUE_NAME=ai.review.tasks
MQ_EXCHANGE=ai.review.exchange
MQ_CONSUMER_GROUP=ai-review-consumer
MINIO_ENDPOINT=http://minio:9000
MINIO_ACCESS_KEY=minio
MINIO_SECRET_KEY=replace-me
MINIO_BUCKET=review-reports
VECTOR_DB_URL=postgresql://vector:replace-me@vector-db:5432/vector
VECTOR_BACKEND=pgvector
PGVECTOR_TABLE=incident_vectors
PGVECTOR_TOP_K=5
LLM_API_BASE=https://api.openai.com/v1
LLM_API_KEY=replace-me
TELEMETRY_BACKEND=logging

# ===== MySQL =====
MYSQL_DATABASE=review
MYSQL_USER=review
MYSQL_PASSWORD=replace-me
MYSQL_ROOT_PASSWORD=replace-me

# ===== RabbitMQ =====
RABBITMQ_DEFAULT_USER=review
RABBITMQ_DEFAULT_PASS=replace-me

# ===== MinIO =====
MINIO_ROOT_USER=minio
MINIO_ROOT_PASSWORD=replace-me

# ===== Vector DB =====
POSTGRES_DB=vector
POSTGRES_USER=vector
POSTGRES_PASSWORD=replace-me
```

- [ ] **Step 3: 写入 `deploy/README.md`（仅部署相关）**

```markdown
# Production Deploy Assets

- `docker-compose.prod.yml`: 生产单机编排文件
- `.env.prod.example`: 变量模板（复制为 `.env.prod`）
- `nginx/nginx.conf`: 前端静态与 API 反向代理

快速启动：
1. `cp deploy/.env.prod.example deploy/.env.prod`
2. 修改 `deploy/.env.prod` 中所有 `replace-me`
3. `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
```

- [ ] **Step 4: 校验变量文件格式**

Run: `docker compose --env-file deploy/.env.prod.example -f deploy/docker-compose.prod.yml config`
Expected: 首次应失败（因为 compose 尚未创建）

- [ ] **Step 5: Commit**

```bash
git add deploy/.env.prod.example deploy/README.md
git commit -m "chore: add production env template and deploy scaffold"
```

---

### Task 2: 增加 frontend 与 backend 镜像构建文件

**Files:**
- Create: `frontend/Dockerfile`
- Create: `backend/Dockerfile`

- [ ] **Step 1: 为前端写多阶段 Dockerfile**

```dockerfile
# frontend/Dockerfile
FROM node:22-alpine AS builder
WORKDIR /app
COPY package.json pnpm-lock.yaml ./
RUN corepack enable && pnpm install --frozen-lockfile
COPY . .
ARG VITE_API_BASE_URL=/api
ARG VITE_API_KEY=
ARG VITE_API_KEY_HEADER=X-API-Key
ARG VITE_HTTP_TIMEOUT_MS=15000
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}
ENV VITE_API_KEY=${VITE_API_KEY}
ENV VITE_API_KEY_HEADER=${VITE_API_KEY_HEADER}
ENV VITE_HTTP_TIMEOUT_MS=${VITE_HTTP_TIMEOUT_MS}
RUN pnpm build

FROM nginx:1.27-alpine
WORKDIR /usr/share/nginx/html
COPY --from=builder /app/dist/ /usr/share/nginx/html/
COPY ../deploy/nginx/nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

- [ ] **Step 2: 为后端写 Dockerfile**

```dockerfile
# backend/Dockerfile
FROM maven:3.9-eclipse-temurin-17 AS builder
WORKDIR /workspace
COPY pom.xml ./
COPY src ./src
RUN mvn -q -DskipTests package

FROM eclipse-temurin:17-jre
WORKDIR /app
COPY --from=builder /workspace/target/*.jar /app/app.jar
EXPOSE 8080
ENTRYPOINT ["java","-jar","/app/app.jar"]
```

- [ ] **Step 3: 本地构建镜像验证 Dockerfile**

Run: `docker build -t review-frontend:local -f frontend/Dockerfile frontend`
Expected: SUCCESS

Run: `docker build -t review-backend:local -f backend/Dockerfile backend`
Expected: SUCCESS

- [ ] **Step 4: Commit**

```bash
git add frontend/Dockerfile backend/Dockerfile
git commit -m "build: add frontend and backend production Dockerfiles"
```

---

### Task 3: 编写 Nginx 生产配置

**Files:**
- Create: `deploy/nginx/nginx.conf`

- [ ] **Step 1: 写入 Nginx 配置（静态 + API 反代）**

```nginx
server {
    listen 80;
    server_name _;

    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://review-backend:8080/api/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Trace-Id $http_x_trace_id;
        proxy_connect_timeout 5s;
        proxy_read_timeout 60s;
    }

    location /actuator/ {
        proxy_pass http://review-backend:8080/actuator/;
    }
}
```

- [ ] **Step 2: 语法校验**

Run: `docker run --rm -v "$(pwd)/deploy/nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro" nginx:1.27-alpine nginx -t`
Expected: `syntax is ok` + `test is successful`

- [ ] **Step 3: Commit**

```bash
git add deploy/nginx/nginx.conf
git commit -m "feat: add nginx reverse proxy for frontend and backend api"
```

---

### Task 4: 编写 `deploy/docker-compose.prod.yml`

**Files:**
- Create: `deploy/docker-compose.prod.yml`

- [ ] **Step 1: 写入完整 compose（9 服务 + 健康检查 + 卷）**

```yaml
services:
  frontend-nginx:
    build:
      context: ../frontend
      dockerfile: Dockerfile
      args:
        VITE_API_BASE_URL: ${VITE_API_BASE_URL}
        VITE_API_KEY: ${VITE_API_KEY}
        VITE_API_KEY_HEADER: ${VITE_API_KEY_HEADER}
        VITE_HTTP_TIMEOUT_MS: ${VITE_HTTP_TIMEOUT_MS}
    container_name: frontend-nginx
    ports:
      - "80:80"
    depends_on:
      review-backend:
        condition: service_healthy
    restart: unless-stopped
    networks: [app-net]

  review-backend:
    build:
      context: ../backend
      dockerfile: Dockerfile
    container_name: review-backend
    environment:
      SPRING_PROFILES_ACTIVE: ${SPRING_PROFILES_ACTIVE}
      API_KEY: ${API_KEY}
      CALLBACK_TOKEN: ${CALLBACK_TOKEN}
      DB_URL: ${DB_URL}
      DB_USERNAME: ${DB_USERNAME}
      DB_PASSWORD: ${DB_PASSWORD}
      REDIS_HOST: ${REDIS_HOST}
      REDIS_PORT: ${REDIS_PORT}
      MQ_BINDER: ${MQ_BINDER}
      RABBITMQ_HOST: ${RABBITMQ_HOST}
      RABBITMQ_PORT: ${RABBITMQ_PORT}
      PYTHON_BASE_URL: ${PYTHON_BASE_URL}
      PYTHON_SYNC_PATH: ${PYTHON_SYNC_PATH}
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:8080/actuator/health >/dev/null || exit 1"]
      interval: 15s
      timeout: 5s
      retries: 10
      start_period: 30s
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy
      python-ai:
        condition: service_healthy
    restart: unless-stopped
    networks: [app-net]

  python-ai:
    build:
      context: ../.worktrees/python-ai/python
      dockerfile: Dockerfile
    container_name: python-ai
    environment:
      APP_ENV: ${APP_ENV}
      APP_HOST: ${APP_HOST}
      APP_PORT: ${APP_PORT}
      PERSISTENCE_BACKEND: ${PERSISTENCE_BACKEND}
      MQ_BACKEND: ${MQ_BACKEND}
      MYSQL_URL: ${MYSQL_URL}
      REDIS_URL: ${REDIS_URL}
      RABBITMQ_URL: ${RABBITMQ_URL}
      MQ_TOPIC: ${MQ_TOPIC}
      MQ_QUEUE_NAME: ${MQ_QUEUE_NAME}
      MQ_EXCHANGE: ${MQ_EXCHANGE}
      MQ_CONSUMER_GROUP: ${MQ_CONSUMER_GROUP}
      MINIO_ENDPOINT: ${MINIO_ENDPOINT}
      MINIO_ACCESS_KEY: ${MINIO_ACCESS_KEY}
      MINIO_SECRET_KEY: ${MINIO_SECRET_KEY}
      MINIO_BUCKET: ${MINIO_BUCKET}
      VECTOR_DB_URL: ${VECTOR_DB_URL}
      VECTOR_BACKEND: ${VECTOR_BACKEND}
      PGVECTOR_TABLE: ${PGVECTOR_TABLE}
      PGVECTOR_TOP_K: ${PGVECTOR_TOP_K}
      LLM_API_BASE: ${LLM_API_BASE}
      LLM_API_KEY: ${LLM_API_KEY}
      TELEMETRY_BACKEND: ${TELEMETRY_BACKEND}
    command: ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:8000/ai/health >/dev/null || exit 1"]
      interval: 15s
      timeout: 5s
      retries: 10
      start_period: 20s
    depends_on:
      mysql:
        condition: service_healthy
      redis:
        condition: service_healthy
      rabbitmq:
        condition: service_healthy
      minio:
        condition: service_healthy
      vector-db:
        condition: service_healthy
    restart: unless-stopped
    networks: [app-net]

  python-consumer:
    build:
      context: ../.worktrees/python-ai/python
      dockerfile: Dockerfile
    container_name: python-consumer
    environment:
      APP_ENV: ${APP_ENV}
      PERSISTENCE_BACKEND: ${PERSISTENCE_BACKEND}
      MQ_BACKEND: ${MQ_BACKEND}
      MYSQL_URL: ${MYSQL_URL}
      REDIS_URL: ${REDIS_URL}
      RABBITMQ_URL: ${RABBITMQ_URL}
      MQ_TOPIC: ${MQ_TOPIC}
      MQ_QUEUE_NAME: ${MQ_QUEUE_NAME}
      MQ_EXCHANGE: ${MQ_EXCHANGE}
      MQ_CONSUMER_GROUP: ${MQ_CONSUMER_GROUP}
      MINIO_ENDPOINT: ${MINIO_ENDPOINT}
      MINIO_ACCESS_KEY: ${MINIO_ACCESS_KEY}
      MINIO_SECRET_KEY: ${MINIO_SECRET_KEY}
      MINIO_BUCKET: ${MINIO_BUCKET}
      VECTOR_DB_URL: ${VECTOR_DB_URL}
      VECTOR_BACKEND: ${VECTOR_BACKEND}
      PGVECTOR_TABLE: ${PGVECTOR_TABLE}
      PGVECTOR_TOP_K: ${PGVECTOR_TOP_K}
      LLM_API_BASE: ${LLM_API_BASE}
      LLM_API_KEY: ${LLM_API_KEY}
      TELEMETRY_BACKEND: ${TELEMETRY_BACKEND}
    command: ["python", "mq/consumer.py", "--interval", "1.0"]
    depends_on:
      rabbitmq:
        condition: service_healthy
      python-ai:
        condition: service_healthy
    restart: unless-stopped
    networks: [app-net]

  mysql:
    image: mysql:8.4
    container_name: mysql
    environment:
      MYSQL_DATABASE: ${MYSQL_DATABASE}
      MYSQL_USER: ${MYSQL_USER}
      MYSQL_PASSWORD: ${MYSQL_PASSWORD}
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD}
    command: ["--character-set-server=utf8mb4", "--collation-server=utf8mb4_unicode_ci"]
    volumes:
      - mysql_data:/var/lib/mysql
    healthcheck:
      test: ["CMD-SHELL", "mysqladmin ping -h localhost -uroot -p$$MYSQL_ROOT_PASSWORD --silent"]
      interval: 10s
      timeout: 5s
      retries: 20
      start_period: 30s
    restart: unless-stopped
    networks: [app-net]

  redis:
    image: redis:7-alpine
    container_name: redis
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 20
    restart: unless-stopped
    networks: [app-net]

  rabbitmq:
    image: rabbitmq:3.13-management
    container_name: rabbitmq
    environment:
      RABBITMQ_DEFAULT_USER: ${RABBITMQ_DEFAULT_USER}
      RABBITMQ_DEFAULT_PASS: ${RABBITMQ_DEFAULT_PASS}
    ports:
      - "15672:15672"
    volumes:
      - rabbitmq_data:/var/lib/rabbitmq
    healthcheck:
      test: ["CMD", "rabbitmq-diagnostics", "ping"]
      interval: 10s
      timeout: 5s
      retries: 20
    restart: unless-stopped
    networks: [app-net]

  minio:
    image: minio/minio:latest
    container_name: minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_ROOT_USER}
      MINIO_ROOT_PASSWORD: ${MINIO_ROOT_PASSWORD}
    ports:
      - "9001:9001"
    volumes:
      - minio_data:/data
    healthcheck:
      test: ["CMD-SHELL", "wget -qO- http://localhost:9000/minio/health/live >/dev/null || exit 1"]
      interval: 10s
      timeout: 5s
      retries: 20
    restart: unless-stopped
    networks: [app-net]

  vector-db:
    image: pgvector/pgvector:pg16
    container_name: vector-db
    environment:
      POSTGRES_DB: ${POSTGRES_DB}
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    volumes:
      - vector_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 10s
      timeout: 5s
      retries: 20
    restart: unless-stopped
    networks: [app-net]

networks:
  app-net:
    driver: bridge

volumes:
  mysql_data:
  redis_data:
  rabbitmq_data:
  minio_data:
  vector_data:
```

- [ ] **Step 2: 运行 compose 语法渲染检查**

Run: `docker compose --env-file deploy/.env.prod.example -f deploy/docker-compose.prod.yml config > /tmp/review-stack-config.yaml`
Expected: 命令成功并生成渲染后的配置文件

- [ ] **Step 3: 校验关键服务都存在**

Run: `docker compose --env-file deploy/.env.prod.example -f deploy/docker-compose.prod.yml config --services`
Expected output includes: `frontend-nginx review-backend python-ai python-consumer mysql redis rabbitmq minio vector-db`

- [ ] **Step 4: Commit**

```bash
git add deploy/docker-compose.prod.yml
git commit -m "feat: add single-host production compose stack"
```

---

### Task 5: 文档先行同步（README 与 CLAUDE.md）

**Files:**
- Modify: `README.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: 在 `README.md` 增加“生产单机 Compose 部署”小节**

```markdown
## 生产单机 Compose 部署（HTTP）

部署资产目录：`deploy/`

```bash
cp deploy/.env.prod.example deploy/.env.prod
# 编辑 deploy/.env.prod，将 replace-me 替换为真实值

docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build
```

常用检查：

```bash
docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml ps
curl http://<server-ip>/
curl http://<server-ip>/api/actuator/health
```
```

- [ ] **Step 2: 在 `CLAUDE.md` 的命令附录补充部署命令**

```markdown
### 生产部署（目录：`./deploy`）
- 复制变量模板：`cp deploy/.env.prod.example deploy/.env.prod`
- 启动全栈：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
- 查看状态：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml ps`
- 停止并保留数据：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml down`
```

- [ ] **Step 3: 文档一致性检查**

Run: `grep -n "生产单机 Compose 部署" README.md`
Expected: 输出包含新增章节行号

Run: `grep -n "生产部署（目录：\`./deploy\`）" CLAUDE.md`
Expected: 输出包含新增章节行号

- [ ] **Step 4: Commit**

```bash
git add README.md CLAUDE.md
git commit -m "docs: add production compose deployment guide"
```

---

### Task 6: 联调验证与交付检查

**Files:**
- Test/Verify only

- [ ] **Step 1: 启动全栈（本地或服务器）**

Run: `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
Expected: 9 个服务全部启动

- [ ] **Step 2: 健康状态检查**

Run: `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml ps`
Expected: 关键服务 `healthy`（mysql/redis/rabbitmq/minio/vector-db/python-ai/review-backend）

- [ ] **Step 3: HTTP 可达性检查**

Run: `curl -i http://127.0.0.1/`
Expected: `HTTP/1.1 200 OK`

Run: `curl -i http://127.0.0.1/api/actuator/health`
Expected: `HTTP/1.1 200 OK`

- [ ] **Step 4: 最小业务检查（sync）**

Run:
```bash
curl -sS -X POST http://127.0.0.1/api/review/sync \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{"projectId":"p1","projectName":"demo","prUrl":"http://example/pr/1","diffContent":"+test","mode":"SYNC"}'
```
Expected: 返回 JSON，包含 `taskId` 与风险字段

- [ ] **Step 5: 最小业务检查（async 入队）**

Run:
```bash
curl -sS -X POST http://127.0.0.1/api/review/async \
  -H "Content-Type: application/json" \
  -H "X-API-Key: ${API_KEY}" \
  -d '{"projectId":"p1","projectName":"demo","prUrl":"http://example/pr/2","diffContent":"+test","mode":"ASYNC"}'
```
Expected: 返回 `status=QUEUED`（若后端异步发送未实现，仅记录当前行为）

- [ ] **Step 6: 交付说明与最终提交**

```bash
git add deploy
git commit -m "chore: verify production compose stack and readiness checks"
```

---

## 自检（计划质量）

1. **Spec coverage:**
   - 拓扑（9 服务）→ Task 4
   - 环境变量模板 → Task 1
   - Nginx 反代 → Task 3
   - 健康检查与启动顺序 → Task 4
   - 上线/验收 → Task 6
   - 文档同步（README + CLAUDE.md）→ Task 5

2. **Placeholder scan:**
   - 已避免 `TODO/TBD/待补充`；每个代码步骤含完整片段与命令。

3. **Type/signature consistency:**
   - compose 服务名在全计划内一致：`frontend-nginx/review-backend/python-ai/python-consumer/mysql/redis/rabbitmq/minio/vector-db`。

4. **已知实现前提：**
   - 当前 `python-ai` build context 使用 `../.worktrees/python-ai/python`。若服务器仓库不含该路径，实施时需先同步 Python AI 代码到固定目录（例如 `python/`）再调整 `context`，该调整应在 Task 4 执行前确定。
