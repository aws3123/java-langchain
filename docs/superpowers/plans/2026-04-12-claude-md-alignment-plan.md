# CLAUDE.md Alignment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将最新版协作规范设计完整同步到仓库根目录的 CLAUDE.md，确保内容符合使用规范。

**Architecture:** 以“协作流程约束为主体 + 模块概览 + 命令附录”结构全面覆盖需求，严格遵循 `.claude/settings.json` 和 README 所述行为准则。

**Tech Stack:** Markdown 文档、Claude Code Read/Edit 工具。

---

## 相关文件
- 修改：`CLAUDE.md` — 项目级协作规范，需要被新版内容覆盖。
- 参考：`docs/superpowers/specs/2026-04-12-claude-md-design.md` — 已批准的设计说明，确保实现与其一致。

---

### Task 1: 校验现状与设计一致性

**Files:**
- Read: `CLAUDE.md`
- Read: `docs/superpowers/specs/2026-04-12-claude-md-design.md`

- [ ] **Step 1: 读取当前 CLAUDE.md**

```bash
cat CLAUDE.md
```

确认旧内容仍是之前版本，并记录需要被替换的段落。

- [ ] **Step 2: 打开设计文档**

```bash
cat docs/superpowers/specs/2026-04-12-claude-md-design.md
```

对照其中各章节，列出必须包含的要点（流程约束、worktree 限制、命令附录等）。

### Task 2: 重写 CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: 用 Edit/Write 工具整体覆盖内容**

将 CLAUDE.md 内容替换为下列结构：

```markdown
# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 仓库现状与目标
- 当前仓库主要包含 README.md（规格）与 .claude/settings.json（协作指令），尚未落地前端 / Java / Python 实现。
- Python AI 层代码位于 `D:/Pro/.worktrees/python-ai/python` worktree，仅限此模块使用 worktree；前端与 Java 后端必须在主仓库内开发。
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
> 所有命令需在对应目录执行；如目录尚未创建，请先更新 README/CLAUDE.md 再落地代码。

### Java 后端（假定目录：`./backend`）
- 安装依赖：`mvn clean install -DskipTests`
- 启动服务：`mvn spring-boot:run`
- 全量测试：`mvn test`
- 单测示例：`mvn -Dtest=ReviewTaskServiceTest test`

### Python AI 层（worktree：`D:/Pro/.worktrees/python-ai/python`）
- 安装依赖：`uv sync`
- 启动服务：`uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- 全量测试：`pytest`
- 单测示例：`pytest tests/graph/test_risk_pipeline.py -k "score"`

### 前端（假定目录：`./frontend`）
- 依赖安装：`pnpm install`
- 开发环境：`pnpm dev`
- 构建：`pnpm build`
- 指定测试：`pnpm vitest run src/components/ReviewResultCard.test.tsx`

### 其他基础设施（待落地后补充）
- 数据迁移脚本、LangGraph 调试、MQ 模拟等命令需在实现时同步更新 README/CLAUDE.md。

## 其他要求
- 继续使用中文沟通；涉及英文命令/文件名保持原样。
- 高风险或跨模块决策需记录并可审计。
- 若新增 Tool 能力或链路变化，须在 README 与本文件同步说明。
```

- [ ] **Step 2: 保存并确保无残留旧段落**

使用 `cat CLAUDE.md` 复查，确认内容与上方片段完全一致。

### Task 3: 合规性检查

**Files:**
- Read: `CLAUDE.md`

- [ ] **Step 1: 对照 .claude/settings.json 与 README**

```bash
cat .claude/settings.json
cat README.md
```

确保 CLAUDE.md 与其中关于中文沟通、Plan 流程、Tool 记录等要求一致。

- [ ] **Step 2: 终审 CLAUDE.md**

```bash
diff -u <(cat docs/superpowers/specs/2026-04-12-claude-md-design.md) <(cat CLAUDE.md)
```

人工确认核心约束条目全部覆盖，必要时微调文本保持一致性。

### Task 4: 提交与说明

**Files:**
- `CLAUDE.md`

- [ ] **Step 1: git diff 校验**

```bash
git status -sb
git diff --stat CLAUDE.md
```

确保只有 CLAUDE.md 发生变化。

- [ ] **Step 2: 通知用户**

总结已更新内容（流程约束、worktree 限制、命令附录等），并说明任务完成。