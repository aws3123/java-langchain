# CLAUDE.md 协作规范设计（2026-04-12）

## 1. 背景与目标
- 仓库：AI Code Review Sentinel，目前仅含规格文档，尚未落地前端 / Java / Python 代码。
- CLAUDE.md 需指导未来 Claude Code 在本仓库的协作方式，重点强调流程约束与命令提示，而非实现细节。
- 目标：形成一份以协作流程为主、命令附录化的文档，确保后续开发遵循“Plan → Spec → Implementation”的节奏，并保持 README 与 CLAUDE.md 同步。

## 2. 协作流程与约束
### 2.1 Plan → Spec → Implementation
1. 所有非微小变更必须先进入 Plan 模式，确认实现思路。
2. Plan 通过后需在 docs/superpowers/specs/ 中写入 Spec，并经用户确认。
3. 获批后方可实施；实现过程中若范围变动需回到 Plan/Spec 步骤。

### 2.2 文档同步优先
- 新目录、依赖、命令或约束出现时，必须先更新 README.md 与 CLAUDE.md，再开展编码。
- 若某模块尚未创建，也要在 README/CLAUDE.md 中说明计划路径（例如 `backend/`, `frontend/`, Python worktree）。

### 2.3 Tool、日志与执行规范
- 遵循 .claude/settings.json：Tool 调用要留痕，遵循审批指引。
- 任意命令或流程卡顿超过 **30 秒**，需立即停止并向用户报告。
- 任务完成后必须向用户明确说明“任务执行完成”。

### 2.4 Worktree 限制
- 仅 **Python AI 层**（位于 `D:/Pro/.worktrees/python-ai/python`）允许使用 worktree。
- 前端与 Java 后端都必须在主仓库目录内开发，禁止创建 worktree。

### 2.5 高风险决策
- 上线策略、规则变更等高风险操作必须保留人机协同与审计记录。
- 需要明确降级路径与回滚方式；若涉及第三方依赖更新，提前同步用户。

## 3. 模块协作概览（简述）
- **实时链路**：前端 → Java 后端 → HTTP → Python AI 层 → LangGraph Workflow → LLM → 返回给 Java → 前端展示。
- **异步链路**：前端 → Java → MQ（Kafka / RabbitMQ）→ Python → LangGraph → 结果写回（数据库 / 缓存）→ 前端轮询或推送。
- 目前阶段仅需保持高层顺序说明，具体接口与实现细节待后续 Spec 细化。

## 4. 常用命令附录（待代码落地时同步更新）
### 4.1 Java 后端（目录：`./backend`）
- 安装依赖：`mvn clean install -DskipTests`
- 启动服务：`mvn spring-boot:run`
- 全量测试：`mvn test`
- 单测示例：`mvn -Dtest=ReviewTaskServiceTest test`

### 4.2 Python AI 层（worktree：`D:/Pro/.worktrees/python-ai/python`）
- 安装依赖：`uv sync`
- 启动服务：`uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- 全量测试：`pytest`
- 单测示例：`pytest tests/graph/test_risk_pipeline.py -k "score"`

### 4.3 前端（目录：`./frontend`）
- 依赖安装：`pnpm install`
- 开发环境：`pnpm dev`
- 构建：`pnpm build`
- 指定测试：`pnpm vitest run src/components/ReviewResultCard.test.tsx`

## 5. 其他要求
- 所有 Tool 能力与调用记录需要在相关文档中补充说明，必要时同步 README。
- 继续使用中文沟通，涉及英文命令、文件名保持原样。
- 后续若新增基础设施命令（迁移脚本、LangGraph 调试等），需在 CLAUDE.md 的附录区域扩充。
