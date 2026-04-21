# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 仓库现状与目标
- 仓库已落地三端目录：`frontend/`、`backend/` 与 Python AI 层（`D:/Pro/.worktrees/python-ai/python`）。
- Python AI 层在 worktree 内开发；前端与 Java 后端必须在主仓库内开发。
- Python AI 层当前已实现 FastAPI 路由、LangGraph 节点流水线（`diff -> classifier -> rules -> rag -> scoring -> report`）、typed ToolRegistry、节点日志记录、可切换 MQ backend（`inmemory|kafka|rabbitmq`）、基础部署文件（Dockerfile/Compose），并进入 Stage C（默认真实数据后端：MySQL/Redis/MinIO/pgvector）。
- 所有实现须以 README 描述的“AI Code Review Sentinel”架构为准，并保持中文沟通。

## 协作流程与约束
### 1. Plan → Spec → Implementation
1. 除极小改动外，必须先 EnterPlanMode，明确范围与步骤。
2. Plan 通过后在 `docs/superpowers/specs/` 内撰写 Spec，获得用户确认。
3. 实施阶段若范围变化，需回到 Plan/Spec 重新确认。

### 2. 文档同步优先
- 变更目录、依赖或命令前，务必先更新 README.md 与本文件，确保文档先行。
- 代码尚未创建的模块，也要在 README/CLAUDE.md 中说明计划目录与命令。

### 3. Tool、日志与执行规范
- 严格遵循 .claude/settings.json；所有 Tool 调用需要记录。
- 任意命令或流程卡顿超过 **30 秒**，必须立即停止并向用户报告。
- 完成任务后需明确告知“任务执行完成”。

### 4. Worktree 限制
- **仅** Python worktree (`D:/Pro/.worktrees/python-ai/python`) 可使用 worktree；其他模块禁止创建/使用 worktree。

### 5. 高风险与审计
- 上线策略、规则调整等高风险工作需保留人机协同记录，并明确降级/回滚手段。

## 模块协作概览（高层）
- **实时链路**：前端 → Java → HTTP → Python → LangGraph → LLM → Java → 前端。
- **异步链路**：前端 → Java → MQ → Python → LangGraph → 结果写回（数据库/缓存）→ 前端轮询/推送。
- 此处保持高层顺序，具体接口由后续 Spec 细化。

## 常用命令附录（待组件落地时同步更新）
> 优先使用与 README 一致的仓库根目录命令写法；如目录尚未创建，请先更新 README/CLAUDE.md 再落地代码。

### Java 后端（推荐在仓库根目录执行）
- 安装依赖：`mvn -f backend/pom.xml clean install -DskipTests`
- 启动服务（dev，默认）：`mvn -f backend/pom.xml spring-boot:run`
- 启动服务（prod）：`mvn -f backend/pom.xml spring-boot:run -Dspring-boot.run.profiles=prod`
- 全量测试：`mvn -f backend/pom.xml test`
- 定向测试（Batch2/3）：`mvn -f backend/pom.xml -Dtest=ReviewServiceTest,ReviewControllerTest,TaskControllerTest,InternalCallbackControllerTest,HandoffControllerTest test`
- 健康检查（建议顺序）：`curl http://localhost:8080/actuator/health/liveness` -> `curl http://localhost:8080/actuator/health/readiness` -> `curl http://localhost:8080/actuator/health`
- 单测示例：`mvn -f backend/pom.xml -Dtest=ReviewTaskRepositoryTest test`
- Java Batch 3 配置文件：`application.yml`（common）+ `application-dev.yml` + `application-prod.yml`
- Java Batch 3 关键环境变量（prod）：`DB_URL`、`DB_USERNAME`、`DB_PASSWORD`、`REDIS_HOST`、`MQ_BINDER`、`PYTHON_BASE_URL`、`API_KEY`、`CALLBACK_TOKEN`

### Python AI 层（worktree：`D:/Pro/.worktrees/python-ai/python`）
- 安装依赖：`uv sync`
- 启动服务：`uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- 启动消费者：`MQ_BACKEND=kafka uv run python mq/consumer.py --interval 1.0`（或 `rabbitmq` / `inmemory`）
- 全量测试：`pytest`
- Stage C 测试：`pytest tests/repositories/test_sql_repositories.py tests/services/test_stage_c_result_storage.py tests/tools/test_incident_search_pgvector.py -q`
- MQ/Telemetry 测试：`pytest tests/mq tests/telemetry -q`
- 单测示例：`pytest tests/graph/test_pipeline.py -q`
- Graph 节点顺序：`diff -> classifier -> rules -> rag -> scoring -> report`
- 默认 ToolRegistry：`diff_analyzer`、`sql_risk_checker`、`api_breaking_checker`、`incident_search`、`test_coverage_checker`、`config_change_checker`

### 前端（假定目录：`./frontend`）
- 依赖安装：`pnpm install`
- 开发环境：`pnpm dev`
- 构建：`pnpm build`
- 指定测试：`pnpm vitest run src/tests/submitForm.test.tsx`

### 生产部署（目录：`./deploy`）
- 复制模板：`cp deploy/.env.prod.example deploy/.env.prod`（复制后编辑 `deploy/.env.prod`，将 `replace-me` 替换为真实值）
- 安全约束：前端不再暴露 `VITE_API_KEY`，由 Nginx 在容器内注入后端鉴权头（`BACKEND_API_KEY <- API_KEY`）。
- 启动：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
- 查看状态：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml ps`
- 健康检查：`curl http://<server-ip>/`、`curl http://<server-ip>/actuator/health/liveness`、`curl http://<server-ip>/actuator/health/readiness`、`curl http://<server-ip>/actuator/health`
- 停止并保留数据（down）：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml down`

### 其他基础设施（待落地后补充）
- 数据迁移脚本、LangGraph 调试、MQ 模拟等命令需在实现时同步更新 README/CLAUDE.md。

## 其他要求
- 继续使用中文沟通；涉及英文命令/文件名保持原样。
- 高风险或跨模块决策需记录并可审计。
- 若新增 Tool 能力或链路变化，须在 README 与本文件同步说明。