# 前端并行开发阶段设计（Vue + MSW Mock）

## 1. 背景与目标
- 项目：AI Code Review Sentinel，要求前端、Java、Python AI 三端并行推进。
- 当前阶段：后端仍处于 stub/契约整理期，Python AI 尚未接入。
- 目标：在 Vue 技术栈下完成同步 + 异步审查链路的前端界面骨架，通过 MSW Mock 对齐 API 契约，为后续真实联调留出扩展点。
- 范围：PR 提交表单、同步结果展示、异步任务面板、全局通知与错误提示；所有数据由 MSW 提供，暂不直接访问真实 API。

## 2. 页面与组件划分
```
frontend/
  src/
    main.ts
    App.vue (+ AppHeader)
    router/
      index.ts           # '/' -> ReviewPage, '/tasks' -> TaskDashboard
    stores/
      taskStore.ts       # Pinia store: tasks + notifications
    types/
      api.ts             # DTO interface，与 api-contract 同步
    mocks/
      handlers.ts        # MSW handlers
    components/
      review/
        ReviewForm.vue
        ReviewResultCard.vue
        ResultFallback.vue
        RecentLogsPanel.vue (可选)
      tasks/
        TaskFilterBar.vue
        TaskStatusTable.vue
        TaskLogsDrawer.vue
      feedback/
        NotificationCenter.vue
    views/
      ReviewPage.vue
      TaskDashboard.vue
```
- `App.vue`：包含路由出口和 `NotificationCenter`，在 header 标记当前模式（stub/live）。
- `ReviewPage`：组合 `ReviewForm`、`ReviewResultContainer`（包装 ResultCard/Fallback）、`RecentLogsPanel`。
- `TaskDashboard`：组合 `TaskFilterBar`、`TaskStatusTable`、`TaskLogsDrawer`。

## 3. 状态管理与数据流
### 3.1 局部状态
- `ReviewForm`：使用组合式 API 管理 `formState = { repo, prUrl, description, diffText, mode }`，包含 loading 与表单验证错误。
- `ReviewResultContainer`：接收父组件传入的 `reviewResult`、`loading`、`error` 状态，只负责展示。

### 3.2 Pinia Store（`useTaskStore`）
- state
  - `tasks: ReviewTaskSummary[]`
  - `notifications: NotificationItem[]`
  - `pollingTimer: number | null`
- getters
  - `filteredTasks(status: TaskStatus | 'ALL')`
  - `pendingCount`
- actions
  - `loadTasks()`：调用 `/api/tasks`，写入 `tasks`；失败时推送 error 通知。
  - `startPolling(intervalMs = 10000)`：若无定时器则每 10 秒 `loadTasks()`；Dashboard 卸载时调用 `stopPolling()`。
  - `fetchLogs(taskId)`：访问 `/api/logs/:id`，供 Drawer 展示。
  - `enqueueNotification({ type, message, meta })` / `dismissNotification(id)`。

### 3.3 数据流
- **同步链路**：
  1. `ReviewForm` 提交 → 请求 `/api/review/sync`。
  2. 成功：`ReviewPage` 更新本地 `reviewResult`，调用 `enqueueNotification(success)`。
  3. 失败：记录 `errorMessage`，展示 `ResultFallback` + 通知。
- **异步链路**：
  1. 点击“异步提交”→ 请求 `/api/review/async`，返回 `{ taskId, status: 'QUEUED' }`。
  2. 调用 `loadTasks()` 刷新，提示“任务已创建”。
  3. 进入 `TaskDashboard` 自动 `startPolling()`，表格根据状态实时更新；任务状态变化触发 info/success 通知。
  4. 点击任务行触发 `fetchLogs(taskId)`，展示日志 & 报告链接。

## 4. API 契约与 MSW Mock
- DTO 定义同步于即将创建的 `docs/api-contract.md`，前端先在 `src/types/api.ts` 以 TypeScript interface 形式占位：
  - `ReviewRequest`、`ReviewSyncResponse`、`ReviewResult`、`ReviewTaskSummary`、`ReviewLogEntry` 等。
- MSW handlers：
  - `POST /api/review/sync`：返回固定 `ReviewResult`（含 score、riskLevel、highlights、recommendations、mode）。
  - `POST /api/review/async`：返回 `{ taskId, status: 'QUEUED', mode: 'stub' }`。
  - `GET /api/tasks`：返回多条任务（状态覆盖 QUEUED/RUNNING/DONE/FAILED）。
  - `GET /api/logs/:taskId`：返回日志数组（步骤、时间、消息、level）。
- 错误模拟：在 MSW 中基于查询参数或随机注入 `ctx.status(500)` 与 `ctx.delay()`，以测试错误提醒与 loading。

## 5. 交互细节
- **ReviewForm**
  - PR URL、描述必填；diff 文本可选但在 UI 上提供上传/粘贴区域。
  - 按钮：主按钮“立即审查（同步）” + 次按钮“投递异步任务”。
  - Loading：表单提交时禁用所有输入，按钮展示 spinner。
- **ReviewResultCard**
  - 头部：评分 + 风险等级色块；右上角显示 `mode`。
  - 内容：
    - 风险摘要（高危点 bullet list）。
    - 历史事故匹配（以 tag + 链接形式）。
    - 建议/测试提示（支持段落或 checklist）。
  - 底部按钮：导出报告（stub）/查看日志。
  - Error/Fallback：若 `reviewResult` 为空且发生错误，展示引导提示切换异步提交。
- **TaskDashboard**
  - Filter pills：ALL、QUEUED、RUNNING、DONE、FAILED。
  - 表格列：任务 ID、PR 名称/标题、状态、最近更新时间、评分预览（若有）、操作。
  - 状态变化时高亮对应行 3 秒并推送通知。
  - `TaskLogsDrawer`：右侧滑出，展示日志 timeline + 下载报告按钮。
- **NotificationCenter**
  - 浮层显示最新 N 条通知，自动 5 秒消失，可手动关闭。
  - 类型：success/info/warning/error（颜色与图标区分）。
- **错误提示**
  - 表单级：输入框下显示具体文本。
  - 全局级：`ResultFallback`、任务表格 EmptyState，并通过通知反馈。

## 6. 测试策略
- **命令**：`pnpm lint`、`pnpm test:run` 必须在提交前运行。
- **单元/组件测试**（Vitest + @vue/test-utils）：
  - `ReviewForm`：验证校验规则、同步/异步按钮触发对应 handler、loading lock。
  - `ReviewResultCard`：不同风险等级、空数据、错误状态渲染。
  - `TaskStatusTable`：过滤逻辑、状态变化高亮。
  - `NotificationCenter`：队列展示与自动消失。
- **Store 测试**：`useTaskStore` 的 actions（`loadTasks`、`startPolling`、`enqueueNotification`）。
- **MSW 集成测试**：在测试环境启用 handlers，验证 `/api/review/*` 和 `/api/tasks*` 行为符合契约。

## 7. 后续扩展点
- 与 Java stub 联调后，将 MSW handlers 切换为 passthrough 或条件开启。
- 在 `taskStore` 引入 WebSocket/SSE 支持以降低轮询延迟。
- 增加用户身份/项目列表等全局状态，可在 Pinia 新建 `userStore`。
- TaskDashboard 支持导出 CSV、图表统计等增强功能。

该设计完成后，前端可以快速搭建演示环境，并为后续真实 API 接入和 Python AI 结果展示提供稳定基础。
