# AI Code Review Sentinel（智能代码审查与发布风险分析系统）

## 项目概述
AI Code Review Sentinel 是一个面向企业级研发场景的智能代码审查与发布风险分析系统。系统采用“Java 业务层 + Python AI 层”双栈架构，通过 LangChain + LangGraph 构建多阶段 Agent Workflow，结合规则引擎、RAG 检索与 Tool 调用，实现：
- 自动化 Diff / PR 风险分析
- 风险评分与可解释说明
- 历史事故相似度匹配
- 测试 / 发布建议生成
- 人机协同审查闭环

## 架构分层与设计原则
| 层级 | 技术栈 | 核心职责 |
| --- | --- | --- |
| 前端 | Vue / React | PR 提交、查看审查结果与报告下载 |
| Java 后端 | Spring Boot 3.x、Spring Security + JWT、MyBatis / JPA | 业务编排、权限控制、数据管理、任务调度、MQ 协调 |
| Python AI 层 | FastAPI、LangChain、LangGraph、Pydantic | Agent Workflow 编排、RAG、Tool 调用、模型接入 |
| 数据层 | MySQL、Redis、向量数据库（Milvus / pgvector / Qdrant）、MinIO | 结构化数据、缓存、向量检索、原始 diff / 报告存储 |

设计原则：业务与 AI 解耦；短链路 HTTP、长链路 MQ；Agent Workflow 驱动 AI；规则 + LLM 双判；支持 Human-in-the-loop。

## 核心业务流程
### 1. 实时审查链路（同步）
前端 → Java → HTTP → Python → LangGraph → LLM → 返回结果。
- 适用于小规模 PR、需要快速反馈的场景。
- Java 同步调用 Python AI 层，LangGraph 执行完整推理后返回风险评分与建议。

### 2. 异步审查链路（推荐）
前端 → Java → MQ（Kafka / RabbitMQ）→ Python → LangGraph → 结果回写 → 前端查询。
- 适用于大规模代码扫描、发布前集中检查。
- Java 投递 MQ 任务，Python 消费后执行 LangGraph，结果写回数据库/缓存并通知前端轮询或推送。

## LangGraph Agent Workflow
1. Diff 解析
2. 变更分类（controller / service / sql / config）
3. 规则检测 / 静态分析
4. RAG 检索（历史事故 / 规范 / 文档）
5. Tool 调用（SQL / API / 测试）
6. 风险评分（影响范围、接口兼容、缓存一致性等维度）
7. LLM 总结报告（生成可解释说明与建议）
8. 人工确认（高风险必须人工复核，允许反馈学习）

每个节点记录耗时、输入输出和重试状态，支持降级与回放。

## Tool 能力清单（LangChain Tools，可扩展 MCP Tool）
| Tool | 功能 |
| --- | --- |
| `diff_analyzer` | 解析代码 Diff，提取文件/模块/风险点 |
| `sql_risk_checker` | SQL 语句风险检测（锁、索引、权限等） |
| `api_breaking_checker` | 接口兼容性检查，识别潜在 breaking change |
| `incident_search` | 检索历史事故 / 案例，提高解释性 |
| `test_coverage_checker` | 评估测试覆盖率、缺失测试建议 |
| `config_change_checker` | 配置变更分析，匹配策略/缓存风险 |

> Python AI 层当前由 `GraphBuilder` 组装固定节点顺序：`diff -> classifier -> rules -> rag -> scoring -> report`，并对每个节点写入审计日志。

## 技术选型
- **Java 侧**：Java 17/21、Spring Boot 3.x、Spring Security + JWT、MyBatis / JPA、MySQL、Redis、Kafka / RabbitMQ、MinIO。
- **Python 侧**：Python 3.11+、FastAPI、LangChain、LangGraph、Pydantic、向量数据库（Milvus / pgvector / Qdrant）。
- **AI 能力**：兼容 OpenAI API 的 LLM、Embedding 模型、可选 Rerank 模型。

## 数据设计
- **MySQL**：`user`、`project`、`pr_record`、`review_task`、`review_result`、`review_log` 等表存储用户、项目、PR 记录、任务状态、结果与日志。
- **Redis**：会话缓存、任务状态缓存、幂等控制键、限流数据。
- **MinIO**：存储原始 diff、生成的报告或附件。
- **向量数据库**：存放历史事故向量、文档向量，支撑 RAG 检索。

## 风险评分模型与人机协同
- 评分维度：影响范围、SQL 风险、接口兼容性、缓存一致性、配置风险、测试覆盖、历史事故相似度。
- 高风险必须人工确认，记录人工反馈并用于策略/模型迭代。
- 支持反馈学习，通过用户标注优化规则与模型权重。

## 可观测性与降级策略
- 记录每个 LangGraph 节点耗时、Tool 调用日志、Prompt/Response。
- AI 服务不可用时自动降级为规则检测结果。
- MQ 失败具备重试机制；通过 Redis 做幂等控制。

## 通信设计
- Java ↔ Python 主链路采用 HTTP，保证同步场景的简洁与可控。
- 长耗时任务经 Kafka / RabbitMQ 解耦（Python AI 层支持 `MQ_BACKEND=inmemory|kafka|rabbitmq` 可切换）。
- MCP 适合 Tool 接入，不作为主服务通信；可选升级为 gRPC 提升性能。

## 项目亮点与面试话术
- Java + Python 分层，实现业务与 AI 解耦。
- HTTP + MQ 混合通信模式兼顾实时性与吞吐。
- LangGraph 构建多阶段 Agent Workflow，融合规则与 LLM。
- RAG + Tool Calling 提供可解释审查与历史事故匹配。
- 风险评分模型 + 人机协同确保安全上线。
- 提供完整可观测性、幂等控制与降级策略。

**面试话术（可直接使用）**：
> 我的项目核心不是简单调用大模型，而是设计了一套 AI 后端架构。Java 负责业务系统、权限、数据和任务调度，Python 负责 LangChain 和 LangGraph 的 Agent workflow 编排。系统通过 HTTP 实现同步调用，通过 MQ 解耦长耗时任务，LangGraph 负责多阶段推理、工具调用和状态管理。这个架构不仅支持代码审查，也可以扩展到运维分析、知识库等场景。

## 本地部署
### Java 后端（Batch 3 配置）
- 配置文件拆分：
  - `backend/src/main/resources/application.yml`（公共配置）
  - `backend/src/main/resources/application-dev.yml`（本地开发）
  - `backend/src/main/resources/application-prod.yml`（生产环境）
- 启动（dev，默认）：`mvn -f backend/pom.xml spring-boot:run`
- 启动（prod）：`mvn -f backend/pom.xml spring-boot:run -Dspring-boot.run.profiles=prod`
- 全量测试：`mvn -f backend/pom.xml test`
- 生产环境关键变量（示例）：
  - `DB_URL`、`DB_USERNAME`、`DB_PASSWORD`
  - `REDIS_HOST`、`REDIS_PORT`
  - `MQ_BINDER`（`kafka` 或 `rabbit`）
  - `MQ_BINDER`（`kafka` 或 `rabbit`）
  - `KAFKA_BOOTSTRAP` / `RABBITMQ_HOST`、`RABBITMQ_PORT`
  - `PYTHON_BASE_URL`、`PYTHON_SYNC_PATH`
  - `API_KEY`、`CALLBACK_TOKEN`
- 可观测性：
  - 请求链路自动注入并回传 `X-Trace-Id`
  - 错误响应体 `traceId` 与日志 MDC 对齐
  - 健康检查入口：`GET /actuator/health`（overall，兼容既有部署探活）
  - 存活探针：`GET /actuator/health/liveness`（仅表示进程存活）
  - 就绪探针：`GET /actuator/health/readiness`（反映下游依赖就绪）

### Python AI 层
- 在 `D:/Pro/.worktrees/python-ai/python` 目录可使用 Docker Compose 启动 Python 服务与依赖。
- 阶段 C 默认真实数据后端（MySQL、Redis、MinIO、pgvector）；可通过 `PERSISTENCE_BACKEND=inmemory` 回退模拟实现。
- 默认消息后端建议与真实链路一致（`MQ_BACKEND=kafka|rabbitmq`），也可切到 `inmemory` 做快速联调。

### 前端（目录：`./frontend`）
- 依赖安装：`pnpm install`
- 开发环境：`pnpm dev`
- 构建：`pnpm build`
- 指定测试：`pnpm vitest run src/tests/submitForm.test.tsx`

### 生产单机 Compose 部署（HTTP）
- 复制生产环境变量模板：`cp deploy/.env.prod.example deploy/.env.prod`
- 编辑 `deploy/.env.prod`，将所有 `replace-me` 占位符替换为真实值。
- 安全约束：前端不再暴露 `VITE_API_KEY`，由 Nginx 在容器内注入后端鉴权头（`BACKEND_API_KEY <- API_KEY`）。
- 启动命令：`docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml up -d --build`
- 检查命令：
  - `docker compose --env-file deploy/.env.prod -f deploy/docker-compose.prod.yml ps`
  - `curl http://<server-ip>/`
  - `curl http://<server-ip>/actuator/health`
  - `curl http://<server-ip>/actuator/health/liveness`
  - `curl http://<server-ip>/actuator/health/readiness`

> 网关路径规则：`/api/*` 转发业务接口，`/actuator/*` 转发健康与运维接口。

### 联调验收（Java + Python）
- `GET /actuator/health`（overall）
- `GET /actuator/health/liveness`
- `GET /actuator/health/readiness`
- `POST /api/review/sync`
- `POST /api/review/async`
- `POST /api/internal/review/callback`
- `GET /api/review/tasks/{taskId}`
- `GET /api/review/handoff/{taskId}`
- `POST /api/review/handoff/{taskId}`

## 使用与维护建议
- 所有后续开发需先阅读本 README 与 .claude 协作说明。
- 若规格变更，需同步更新 README 与 .claude，确保流程、工具列表与约束一致。
- 高风险决策应保留人机协同环节及日志，确保可追溯。