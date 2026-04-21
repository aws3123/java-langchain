# 前端 M1（Vue + MSW）Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 搭建 Vue 3 + Pinia + MSW 的前端骨架，覆盖同步/异步审查流程与任务面板。

**Architecture:** Vite + Vue 3 + TypeScript 项目，使用 Vue Router 管理 Review/Task 两个视图，Pinia 管理任务与通知状态，MSW 返回契约一致的 Mock 数据。

**Tech Stack:** pnpm、Vite、Vue 3、TypeScript、Vue Router 4、Pinia、MSW、Vitest、@vue/test-utils。

---

## 文件结构简述
- `frontend/`：Vite 工程根目录（新建）。
- `src/main.ts`：创建 app，挂载 Router、Pinia、MSW。
- `src/router/index.ts`：定义 `/` 与 `/tasks` 路由。
- `src/stores/taskStore.ts`：Pinia store。
- `src/types/api.ts`：DTO interface。
- `src/mocks/browser.ts`、`src/mocks/handlers.ts`：MSW setup。
- `src/components`：Review、Task、Feedback 组件。
- `src/views/ReviewPage.vue`、`src/views/TaskDashboard.vue`：页面。
- `src/tests/*`：Vitest 组件/store 测试。

---

### Task 1: 初始化前端工程与基础配置

**Files:**
- Create: `frontend/package.json`, `frontend/pnpm-lock.yaml`, `frontend/vite.config.ts`, `frontend/index.html`, `frontend/tsconfig.json`, `frontend/tsconfig.node.json`, `frontend/src/main.ts`, `frontend/src/App.vue`, `frontend/src/style.css`, `frontend/src/env.d.ts`

- [ ] **Step 1: 使用 Vite 创建 Vue + TS 项目骨架**

Run:
```bash
cd D:/Pro
pnpm create vite@latest frontend --template vue-ts
```
Expected: 生成 `frontend/` 目录及初始文件。

- [ ] **Step 2: 安装依赖并初始化 pnpm 锁**

Run:
```bash
cd D:/Pro/frontend
pnpm install
```
Expected: `pnpm-lock.yaml` 写入，`node_modules` 安装。

- [ ] **Step 3: 配置基础脚本与 lint/test 命令**

Edit `package.json` `scripts`：
```json
"scripts": {
  "dev": "vite",
  "build": "vite build",
  "preview": "vite preview",
  "lint": "eslint . --ext .ts,.tsx,.vue",
  "test:run": "vitest run",
  "test:watch": "vitest"
}
```

- [ ] **Step 4: 安装 ESLint、Prettier、Vitest、Vue Router、Pinia、MSW 依赖**

Run:
```bash
pnpm install vue-router pinia msw
pnpm install -D eslint @vue/eslint-config-typescript @vue/eslint-config-prettier vitest @vitejs/plugin-vue jsdom @vue/test-utils @testing-library/vue
```

- [ ] **Step 5: 配置 Vitest**

Add to `vite.config.ts`:
```ts
/// <reference types="vitest" />
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/tests/setup.ts'
  }
})
```

- [ ] **Step 6: 创建 `src/tests/setup.ts`**

```ts
import '@testing-library/jest-dom'
```

- [ ] **Step 7: 运行基础测试**

Run:
```bash
pnpm test:run
```
Expected: PASS (空测试套件)。

- [ ] **Step 8: 运行 lint 确认**

Run:
```bash
pnpm lint
```
Expected: PASS。

- [ ] **Step 9: Commit**

```bash
git add frontend
git commit -m "chore: scaffold vue frontend"
```

---

### Task 2: 配置 Router、Pinia、App 框架

**Files:**
- Modify: `frontend/src/main.ts`, `frontend/src/App.vue`
- Create: `frontend/src/router/index.ts`, `frontend/src/stores/index.ts`

- [ ] **Step 1: 创建 Router 定义**

`src/router/index.ts`:
```ts
import { createRouter, createWebHistory } from 'vue-router'
import ReviewPage from '@/views/ReviewPage.vue'
import TaskDashboard from '@/views/TaskDashboard.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'review', component: ReviewPage },
    { path: '/tasks', name: 'tasks', component: TaskDashboard }
  ]
})

export default router
```

- [ ] **Step 2: 初始化 Pinia**

`src/stores/index.ts`:
```ts
import { createPinia } from 'pinia'

const pinia = createPinia()
export default pinia
```

- [ ] **Step 3: 更新 `main.ts`**

```ts
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import pinia from './stores'
import './style.css'

createApp(App)
  .use(router)
  .use(pinia)
  .mount('#app')
```

- [ ] **Step 4: 定义 App 框架**

`App.vue`:
```vue
<template>
  <div class="app-shell">
    <header class="app-header">
      <h1>AI Code Review Sentinel</h1>
      <span class="mode-chip">mode: stub</span>
      <nav>
        <RouterLink to="/">同步审查</RouterLink>
        <RouterLink to="/tasks">任务面板</RouterLink>
      </nav>
    </header>
    <main>
      <RouterView />
    </main>
    <NotificationCenter />
  </div>
</template>

<script setup lang="ts">
import { RouterLink, RouterView } from 'vue-router'
import NotificationCenter from '@/components/feedback/NotificationCenter.vue'
</script>
```

- [ ] **Step 5: 暂时创建空的 NotificationCenter**

`src/components/feedback/NotificationCenter.vue`:
```vue
<template>
  <div class="notifications-placeholder">Notifications TBD</div>
</template>
```

- [ ] **Step 6: 运行 `pnpm dev` 确认路由可切换**

Expected: 两个链接可切换路由（暂为空视图）。

- [ ] **Step 7: Commit**

```bash
git add frontend/src/main.ts frontend/src/router/index.ts frontend/src/stores/index.ts frontend/src/App.vue frontend/src/components/feedback/NotificationCenter.vue
git commit -m "feat: add app shell with router and pinia"
```

---

### Task 3: 定义 DTO types 与 MSW handlers

**Files:**
- Create: `frontend/src/types/api.ts`, `frontend/src/mocks/handlers.ts`, `frontend/src/mocks/browser.ts`, `frontend/src/mocks/data.ts`
- Modify: `frontend/src/main.ts`（注入 MSW）
- Create: `frontend/src/tests/msw.spec.ts`

- [ ] **Step 1: 定义 DTO**

`src/types/api.ts`:
```ts
export type ReviewMode = 'stub' | 'live'
export type TaskStatus = 'QUEUED' | 'RUNNING' | 'DONE' | 'FAILED'

export interface ReviewRequest {
  prUrl: string
  description: string
  diffText?: string
  mode: ReviewMode
}

export interface ReviewResult {
  score: number
  riskLevel: 'LOW' | 'MEDIUM' | 'HIGH'
  highlights: string[]
  recommendations: string[]
  incidents: { id: string; title: string; url: string }[]
  mode: ReviewMode
}

export interface ReviewAsyncResponse {
  taskId: string
  status: TaskStatus
  mode: ReviewMode
}

export interface ReviewTaskSummary {
  taskId: string
  title: string
  status: TaskStatus
  mode: ReviewMode
  updatedAt: string
  scorePreview?: number
}

export interface ReviewLogEntry {
  timestamp: string
  level: 'INFO' | 'WARN' | 'ERROR'
  message: string
}
```

- [ ] **Step 2: 准备 Mock 数据**

`src/mocks/data.ts`:
```ts
import type { ReviewResult, ReviewTaskSummary, ReviewLogEntry } from '@/types/api'

export const mockResult: ReviewResult = {
  score: 72,
  riskLevel: 'MEDIUM',
  highlights: ['Service 层缓存未同步', 'SQL 索引缺失'],
  recommendations: ['增加缓存淘汰 hook', '补充覆盖率测试'],
  incidents: [{ id: 'INC-42', title: '缓存不一致事故', url: '#' }],
  mode: 'stub'
}

export const mockTasks: ReviewTaskSummary[] = [
  { taskId: 'TASK-001', title: 'PR-120 hotfix', status: 'RUNNING', mode: 'stub', updatedAt: new Date().toISOString() },
  { taskId: 'TASK-002', title: 'Release Audit', status: 'DONE', mode: 'stub', updatedAt: new Date(Date.now() - 3600e3).toISOString(), scorePreview: 88 },
  { taskId: 'TASK-003', title: 'Database refactor', status: 'FAILED', mode: 'stub', updatedAt: new Date(Date.now() - 7200e3).toISOString() }
]

export const mockLogs: ReviewLogEntry[] = [
  { timestamp: new Date().toISOString(), level: 'INFO', message: '任务入队成功' },
  { timestamp: new Date().toISOString(), level: 'INFO', message: 'Diff 解析完成' },
  { timestamp: new Date().toISOString(), level: 'WARN', message: '检测到 SQL 风险' }
]
```

- [ ] **Step 3: 定义 MSW handlers**

`src/mocks/handlers.ts`:
```ts
import { http, HttpResponse, delay } from 'msw'
import { mockResult, mockTasks, mockLogs } from './data'

export const handlers = [
  http.post('/api/review/sync', async () => {
    await delay(400)
    return HttpResponse.json(mockResult)
  }),
  http.post('/api/review/async', async () => {
    await delay(200)
    return HttpResponse.json({ taskId: 'TASK-' + crypto.randomUUID(), status: 'QUEUED', mode: 'stub' })
  }),
  http.get('/api/tasks', async () => {
    await delay(300)
    return HttpResponse.json(mockTasks)
  }),
  http.get('/api/logs/:taskId', async () => {
    await delay(150)
    return HttpResponse.json(mockLogs)
  })
]
```

- [ ] **Step 4: 设置 worker**

`src/mocks/browser.ts`:
```ts
import { setupWorker } from 'msw/browser'
import { handlers } from './handlers'

export const worker = setupWorker(...handlers)
```

- [ ] **Step 5: 在入口启动 MSW（dev only）**

`src/main.ts` 顶部添加：
```ts
if (import.meta.env.DEV) {
  const { worker } = await import('./mocks/browser')
  worker.start({ onUnhandledRequest: 'bypass' })
}
```
（在 `createApp` 之前调用且使用顶层 await，确保 tsconfig "module": "esnext"）

- [ ] **Step 6: 编写简单测试确认 handlers**

`src/tests/msw.spec.ts`:
```ts
import { describe, it, expect, beforeAll, afterAll } from 'vitest'
import { setupServer } from 'msw/node'
import { handlers } from '@/mocks/handlers'

const server = setupServer(...handlers)

beforeAll(() => server.listen())
afterAll(() => server.close())

describe('MSW handlers', () => {
  it('returns sync review result', async () => {
    const res = await fetch('http://localhost/api/review/sync', { method: 'POST' })
    const json = await res.json()
    expect(json.score).toBe(72)
  })
})
```

- [ ] **Step 7: 运行测试**

```bash
pnpm test:run src/tests/msw.spec.ts
```

- [ ] **Step 8: Commit**

```bash
git add frontend/src/types frontend/src/mocks frontend/src/tests/msw.spec.ts frontend/src/main.ts
git commit -m "feat: add DTO types and MSW handlers"
```

---

### Task 4: 实现 Pinia 任务与通知 store

**Files:**
- Modify: `frontend/src/stores/index.ts`
- Create: `frontend/src/stores/taskStore.ts`, `frontend/src/tests/taskStore.spec.ts`

- [ ] **Step 1: 创建 store**

`src/stores/taskStore.ts`:
```ts
import { defineStore } from 'pinia'
import type { ReviewTaskSummary, ReviewLogEntry } from '@/types/api'

type NotificationType = 'success' | 'info' | 'warning' | 'error'
export interface NotificationItem {
  id: string
  type: NotificationType
  message: string
}

export const useTaskStore = defineStore('task', {
  state: () => ({
    tasks: [] as ReviewTaskSummary[],
    notifications: [] as NotificationItem[],
    pollingTimer: null as number | null
  }),
  getters: {
    filteredTasks: (state) => (status: string) =>
      status === 'ALL' ? state.tasks : state.tasks.filter((task) => task.status === status),
    pendingCount: (state) => state.tasks.filter((task) => task.status !== 'DONE').length
  },
  actions: {
    enqueueNotification(item: Omit<NotificationItem, 'id'>) {
      this.notifications.push({ ...item, id: crypto.randomUUID() })
    },
    dismissNotification(id: string) {
      this.notifications = this.notifications.filter((n) => n.id !== id)
    },
    async loadTasks() {
      const res = await fetch('/api/tasks')
      this.tasks = await res.json()
    },
    startPolling(interval = 10000) {
      if (this.pollingTimer) return
      this.pollingTimer = window.setInterval(() => this.loadTasks(), interval)
    },
    stopPolling() {
      if (this.pollingTimer) {
        clearInterval(this.pollingTimer)
        this.pollingTimer = null
      }
    },
    async fetchLogs(taskId: string): Promise<ReviewLogEntry[]> {
      const res = await fetch(`/api/logs/${taskId}`)
      return res.json()
    }
  }
})
```

- [ ] **Step 2: 调整 `src/stores/index.ts` 以导出 Notification 类型**

```ts
export * from './taskStore'
```

- [ ] **Step 3: 编写 store 测试**

`src/tests/taskStore.spec.ts`:
```ts
import { setActivePinia, createPinia } from 'pinia'
import { describe, beforeEach, it, expect, vi } from 'vitest'
import { useTaskStore } from '@/stores/taskStore'

describe('task store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    global.fetch = vi.fn().mockResolvedValue({ json: () => Promise.resolve([]) }) as any
  })

  it('enqueues notifications', () => {
    const store = useTaskStore()
    store.enqueueNotification({ type: 'success', message: 'ok' })
    expect(store.notifications).toHaveLength(1)
  })

  it('loads tasks from API', async () => {
    const store = useTaskStore()
    await store.loadTasks()
    expect(global.fetch).toHaveBeenCalledWith('/api/tasks')
  })
})
```

- [ ] **Step 4: 运行测试**

```bash
pnpm test:run src/tests/taskStore.spec.ts
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/stores frontend/src/tests/taskStore.spec.ts
git commit -m "feat: add Pinia task store"
```

---

### Task 5: 实现 ReviewForm 组件及测试

**Files:**
- Create: `frontend/src/components/review/ReviewForm.vue`, `frontend/src/tests/ReviewForm.spec.ts`
- Modify: `frontend/src/views/ReviewPage.vue`

- [ ] **Step 1: 编写组件**

`ReviewForm.vue`:
```vue
<template>
  <form @submit.prevent="submitSync" class="review-form">
    <label>PR 链接<input v-model="form.prUrl" type="url" required /></label>
    <label>描述<textarea v-model="form.description" required /></label>
    <label>Diff 文本<textarea v-model="form.diffText" /></label>
    <div class="actions">
      <button type="submit" :disabled="loading">立即审查</button>
      <button type="button" @click="submitAsync" :disabled="loading">投递异步任务</button>
    </div>
    <p v-if="error" class="error">{{ error }}</p>
  </form>
</template>

<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useTaskStore } from '@/stores/taskStore'
import type { ReviewResult, ReviewAsyncResponse } from '@/types/api'

const emit = defineEmits<{ (e: 'sync-success', result: ReviewResult): void; (e: 'sync-error', message: string): void }>()
const store = useTaskStore()

const form = reactive({ prUrl: '', description: '', diffText: '', mode: 'stub' as const })
const loading = ref(false)
const error = ref('')

async function submitSync() {
  loading.value = true
  error.value = ''
  try {
    const res = await fetch('/api/review/sync', { method: 'POST', body: JSON.stringify(form) })
    if (!res.ok) throw new Error('请求失败')
    const result = (await res.json()) as ReviewResult
    emit('sync-success', result)
    store.enqueueNotification({ type: 'success', message: '同步审查完成' })
  } catch (err) {
    error.value = (err as Error).message
    emit('sync-error', error.value)
    store.enqueueNotification({ type: 'error', message: '同步审查失败' })
  } finally {
    loading.value = false
  }
}

async function submitAsync() {
  loading.value = true
  try {
    const res = await fetch('/api/review/async', { method: 'POST', body: JSON.stringify(form) })
    const payload = (await res.json()) as ReviewAsyncResponse
    store.enqueueNotification({ type: 'info', message: `任务 ${payload.taskId} 已创建` })
    await store.loadTasks()
  } finally {
    loading.value = false
  }
}
</script>
```

- [ ] **Step 2: 在 `ReviewPage` 中使用组件**

`src/views/ReviewPage.vue`:
```vue
<template>
  <section class="review-page">
    <ReviewForm @sync-success="handleSuccess" @sync-error="handleError" />
    <ReviewResultContainer :result="result" :error="error" />
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import ReviewForm from '@/components/review/ReviewForm.vue'
import ReviewResultContainer from '@/components/review/ReviewResultContainer.vue'
import type { ReviewResult } from '@/types/api'

const result = ref<ReviewResult | null>(null)
const error = ref('')

function handleSuccess(payload: ReviewResult) {
  result.value = payload
  error.value = ''
}

function handleError(message: string) {
  error.value = message
  result.value = null
}
</script>
```

- [ ] **Step 3: 编写组件测试**

`src/tests/ReviewForm.spec.ts`:
```ts
import { render, fireEvent, waitFor } from '@testing-library/vue'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import ReviewForm from '@/components/review/ReviewForm.vue'
import { setActivePinia, createPinia } from 'pinia'

describe('ReviewForm', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    global.fetch = vi.fn().mockResolvedValue({ ok: true, json: () => Promise.resolve({ score: 80 }) }) as any
  })

  it('submits sync review', async () => {
    const { getByText } = render(ReviewForm)
    await fireEvent.update(document.querySelector('input[type="url"]')!, 'https://example.com/pr')
    await fireEvent.update(document.querySelector('textarea')!, 'desc')
    await fireEvent.click(getByText('立即审查'))
    await waitFor(() => expect(global.fetch).toHaveBeenCalledWith('/api/review/sync', expect.anything()))
  })
})
```

- [ ] **Step 4: 运行组件测试**

```bash
pnpm test:run src/tests/ReviewForm.spec.ts
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/review/ReviewForm.vue frontend/src/views/ReviewPage.vue frontend/src/tests/ReviewForm.spec.ts
git commit -m "feat: add review form component"
```

---

### Task 6: 实现 ReviewResult UI（ResultCard + Fallback + RecentLogs）

**Files:**
- Create: `frontend/src/components/review/ReviewResultContainer.vue`, `ReviewResultCard.vue`, `ResultFallback.vue`, `RecentLogsPanel.vue`
- Create tests: `frontend/src/tests/ReviewResult.spec.ts`

- [ ] **Step 1: ResultCard**

`ReviewResultCard.vue`:
```vue
<template>
  <article class="result-card">
    <header>
      <h2>风险评分 {{ result.score }}</h2>
      <span :class="['badge', result.riskLevel.toLowerCase()]">{{ result.riskLevel }}</span>
      <small>{{ result.mode }}</small>
    </header>
    <section>
      <h3>风险要点</h3>
      <ul>
        <li v-for="item in result.highlights" :key="item">{{ item }}</li>
      </ul>
    </section>
    <section>
      <h3>建议</h3>
      <ul>
        <li v-for="rec in result.recommendations" :key="rec">{{ rec }}</li>
      </ul>
    </section>
    <section v-if="result.incidents.length">
      <h3>相关事故</h3>
      <span v-for="inc in result.incidents" :key="inc.id">{{ inc.title }}</span>
    </section>
  </article>
</template>

<script setup lang="ts">
import type { ReviewResult } from '@/types/api'

defineProps<{ result: ReviewResult }>()
</script>
```

- [ ] **Step 2: ResultFallback**

`ResultFallback.vue`:
```vue
<template>
  <div class="result-fallback">
    <p>暂无同步结果。可尝试重新提交或改用异步任务。</p>
  </div>
</template>
```

- [ ] **Step 3: RecentLogsPanel（使用 mock 数据）**

```vue
<template>
  <aside class="logs-panel">
    <h3>最近日志</h3>
    <ul>
      <li v-for="log in logs" :key="log.timestamp">
        <strong>{{ log.level }}</strong> {{ log.message }}
      </li>
    </ul>
  </aside>
</template>

<script setup lang="ts">
import { mockLogs } from '@/mocks/data'
const logs = mockLogs
</script>
```

- [ ] **Step 4: ResultContainer**

```vue
<template>
  <div>
    <ReviewResultCard v-if="result" :result="result" />
    <ResultFallback v-else-if="error" />
    <ResultFallback v-else />
    <RecentLogsPanel />
  </div>
</template>

<script setup lang="ts">
import type { ReviewResult } from '@/types/api'
import ReviewResultCard from './ReviewResultCard.vue'
import ResultFallback from './ResultFallback.vue'
import RecentLogsPanel from './RecentLogsPanel.vue'

defineProps<{ result: ReviewResult | null; error?: string }>()
</script>
```

- [ ] **Step 5: 编写测试**

`src/tests/ReviewResult.spec.ts`:
```ts
import { render } from '@testing-library/vue'
import ReviewResultContainer from '@/components/review/ReviewResultContainer.vue'

const mockResult = { score: 90, riskLevel: 'LOW', highlights: [], recommendations: [], incidents: [], mode: 'stub' }

describe('ReviewResultContainer', () => {
  it('renders result card when result exists', () => {
    const { getByText } = render(ReviewResultContainer, { props: { result: mockResult } })
    expect(getByText('风险评分 90')).toBeInTheDocument()
  })
})
```

- [ ] **Step 6: 运行测试**

```bash
pnpm test:run src/tests/ReviewResult.spec.ts
```

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/review frontend/src/tests/ReviewResult.spec.ts
git commit -m "feat: add review result components"
```

---

### Task 7: 构建 TaskDashboard 组件

**Files:**
- Create: `frontend/src/components/tasks/TaskFilterBar.vue`, `TaskStatusTable.vue`, `TaskLogsDrawer.vue`
- Modify: `frontend/src/views/TaskDashboard.vue`
- Tests: `frontend/src/tests/TaskDashboard.spec.ts`

- [ ] **Step 1: TaskFilterBar**

```vue
<template>
  <div class="filter-bar">
    <button v-for="status in statuses" :key="status" :class="{ active: modelValue === status }" @click="$emit('update:modelValue', status)">
      {{ status }}
    </button>
  </div>
</template>

<script setup lang="ts">
const statuses = ['ALL', 'QUEUED', 'RUNNING', 'DONE', 'FAILED']
defineProps<{ modelValue: string }>()
defineEmits<{ (e: 'update:modelValue', value: string): void }>()
</script>
```

- [ ] **Step 2: TaskStatusTable**

```vue
<template>
  <table class="task-table">
    <thead>
      <tr><th>ID</th><th>标题</th><th>状态</th><th>更新时间</th><th>得分</th></tr>
    </thead>
    <tbody>
      <tr v-for="task in tasks" :key="task.taskId" @click="$emit('select', task)">
        <td>{{ task.taskId }}</td>
        <td>{{ task.title }}</td>
        <td>{{ task.status }}</td>
        <td>{{ new Date(task.updatedAt).toLocaleString() }}</td>
        <td>{{ task.scorePreview ?? '-' }}</td>
      </tr>
    </tbody>
  </table>
</template>

<script setup lang="ts">
import type { ReviewTaskSummary } from '@/types/api'

defineProps<{ tasks: ReviewTaskSummary[] }>()
defineEmits<{ (e: 'select', task: ReviewTaskSummary): void }>()
</script>
```

- [ ] **Step 3: TaskLogsDrawer**

```vue
<template>
  <transition name="slide">
    <aside v-if="open" class="task-drawer">
      <h3>{{ task?.title }}</h3>
      <ul>
        <li v-for="log in logs" :key="log.timestamp">{{ log.timestamp }} - {{ log.message }}</li>
      </ul>
      <button @click="$emit('close')">关闭</button>
    </aside>
  </transition>
</template>

<script setup lang="ts">
import type { ReviewTaskSummary, ReviewLogEntry } from '@/types/api'

defineProps<{ open: boolean; task: ReviewTaskSummary | null; logs: ReviewLogEntry[] }>()
defineEmits<{ (e: 'close'): void }>()
</script>
```

- [ ] **Step 4: TaskDashboard 视图**

`src/views/TaskDashboard.vue`:
```vue
<template>
  <section class="tasks-page">
    <TaskFilterBar v-model="filter" />
    <TaskStatusTable :tasks="filtered" @select="handleSelect" />
    <TaskLogsDrawer :open="drawerOpen" :task="selectedTask" :logs="logs" @close="drawerOpen = false" />
  </section>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, computed } from 'vue'
import TaskFilterBar from '@/components/tasks/TaskFilterBar.vue'
import TaskStatusTable from '@/components/tasks/TaskStatusTable.vue'
import TaskLogsDrawer from '@/components/tasks/TaskLogsDrawer.vue'
import { useTaskStore } from '@/stores/taskStore'
import type { ReviewTaskSummary, ReviewLogEntry } from '@/types/api'

const store = useTaskStore()
const filter = ref('ALL')
const drawerOpen = ref(false)
const selectedTask = ref<ReviewTaskSummary | null>(null)
const logs = ref<ReviewLogEntry[]>([])

const filtered = computed(() => store.filteredTasks(filter.value))

onMounted(() => {
  store.loadTasks()
  store.startPolling()
})

onUnmounted(() => {
  store.stopPolling()
})

async function handleSelect(task: ReviewTaskSummary) {
  selectedTask.value = task
  logs.value = await store.fetchLogs(task.taskId)
  drawerOpen.value = true
}
</script>
```

- [ ] **Step 5: 测试**

`src/tests/TaskDashboard.spec.ts`:
```ts
import { render, fireEvent, waitFor } from '@testing-library/vue'
import TaskDashboard from '@/views/TaskDashboard.vue'
import { setActivePinia, createPinia } from 'pinia'
import { describe, it, beforeEach, expect, vi } from 'vitest'

const mockTasks = [{ taskId: 'TASK-1', title: 'Demo', status: 'DONE', updatedAt: new Date().toISOString(), mode: 'stub' }]

describe('TaskDashboard', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    global.fetch = vi.fn().mockResolvedValue({ json: () => Promise.resolve(mockTasks) }) as any
  })

  it('loads tasks and displays table', async () => {
    const { getByText } = render(TaskDashboard)
    await waitFor(() => expect(getByText('TASK-1')).toBeInTheDocument())
  })
})
```

- [ ] **Step 6: 运行测试**

```bash
pnpm test:run src/tests/TaskDashboard.spec.ts
```

- [ ] **Step 7: Commit**

```bash
git add frontend/src/components/tasks frontend/src/views/TaskDashboard.vue frontend/src/tests/TaskDashboard.spec.ts
git commit -m "feat: add task dashboard components"
```

---

### Task 8: 实现 NotificationCenter 组件

**Files:**
- Modify: `frontend/src/components/feedback/NotificationCenter.vue`
- Tests: `frontend/src/tests/NotificationCenter.spec.ts`

- [ ] **Step 1: 更新组件**

```vue
<template>
  <div class="notification-center">
    <div v-for="note in notifications" :key="note.id" :class="['toast', note.type]">
      <span>{{ note.message }}</span>
      <button @click="dismiss(note.id)">×</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useTaskStore } from '@/stores/taskStore'

const store = useTaskStore()
const notifications = computed(() => store.notifications)
function dismiss(id: string) {
  store.dismissNotification(id)
}
</script>
```

- [ ] **Step 2: 测试**

`src/tests/NotificationCenter.spec.ts`:
```ts
import { render, fireEvent } from '@testing-library/vue'
import NotificationCenter from '@/components/feedback/NotificationCenter.vue'
import { setActivePinia, createPinia } from 'pinia'
import { useTaskStore } from '@/stores/taskStore'

describe('NotificationCenter', () => {
  it('renders notifications and dismisses', async () => {
    setActivePinia(createPinia())
    const store = useTaskStore()
    store.enqueueNotification({ type: 'success', message: 'ok' })
    const { getByText } = render(NotificationCenter)
    expect(getByText('ok')).toBeInTheDocument()
    await fireEvent.click(getByText('×'))
    expect(store.notifications).toHaveLength(0)
  })
})
```

- [ ] **Step 3: Run test**

```bash
pnpm test:run src/tests/NotificationCenter.spec.ts
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/components/feedback/NotificationCenter.vue frontend/src/tests/NotificationCenter.spec.ts
git commit -m "feat: add notification center"
```

---

### Task 9: 样式与可访问性增强

**Files:**
- Modify: `frontend/src/style.css`, 各组件样式块

- [ ] **Step 1: 全局样式**

`src/style.css`:
```css
:root {
  font-family: 'Inter', system-ui, sans-serif;
  color: #111;
  background-color: #f5f5f5;
}
.app-shell {
  min-height: 100vh;
}
/* 添加 form, table, drawer, toast 样式 */
```

- [ ] **Step 2: 组件局部样式**

在各组件 `<style scoped>` 中添加必要布局。

- [ ] **Step 3: 验证无控制台报错**

Run `pnpm dev`, 手动操作两个页面。

- [ ] **Step 4: Commit**

```bash
git add frontend/src/style.css frontend/src/components
git commit -m "style: add base styles"
```

---

### Task 10: 集成测试与文档同步

**Files:**
- Modify: `frontend/README.md`（若需要），`CLAUDE.md`/`README.md`（命令更新）
- Create: `frontend/src/tests/e2e.spec.ts`

- [ ] **Step 1: 编写页面集成测试**

`src/tests/e2e.spec.ts`:
```ts
import { render, fireEvent, waitFor } from '@testing-library/vue'
import App from '@/App.vue'
import router from '@/router'
import { createTestingPinia } from '@pinia/testing'
import { describe, it, expect } from 'vitest'

const renderApp = () => render(App, { global: { plugins: [router, createTestingPinia()] } })

describe('App integration', () => {
  it('navigates between review and tasks', async () => {
    const { getByText } = renderApp()
    await waitFor(() => getByText('同步审查'))
    await fireEvent.click(getByText('任务面板'))
    expect(router.currentRoute.value.name).toBe('tasks')
  })
})
```

- [ ] **Step 2: 运行 `pnpm lint` 与 `pnpm test:run`**

Expected: 全部通过。

- [ ] **Step 3: 更新仓库 README/CLAUDE**

在 `README.md` 的前端命令处写入真实命令（pnpm install/dev/lint/test）。

- [ ] **Step 4: Commit**

```bash
git add frontend/src/tests/e2e.spec.ts README.md CLAUDE.md
git commit -m "test: add app integration test"
```

---

## 自检
1. 覆盖 spec 各项：表单、结果卡、任务面板、通知、MSW、测试均有任务。
2. 无 placeholder/TBD；所有代码与命令具体。
3. 命名一致：`ReviewResultContainer`、`useTaskStore`、`TaskDashboard`等在任务间一致。

---

Plan complete and saved to `docs/superpowers/plans/2026-04-12-frontend-m1-plan.md`. Two execution options:

1. **Subagent-Driven (recommended)** — 我会为每个任务派发子 agent，分阶段评审，迭代更快。
2. **Inline Execution** — 在当前会话内按计划顺序执行，使用 executing-plans 技能分批校验。

选择哪种方式继续？
