import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { TaskDetailPage } from './TaskDetailPage'
import { useTaskStore } from '../store/taskStore'
import { useResultStore } from '../store/resultStore'
import { useLogStore } from '../store/logStore'
import type { HandoffRequest } from '../types/review'

vi.mock('../hooks/useTaskPolling', () => ({
  useTaskPolling: vi.fn(),
}))

vi.mock('../api/task', async (importOriginal) => {
  const actual = (await importOriginal()) as Record<string, unknown>
  return {
    ...actual,
    fetchTask: vi.fn(async (taskId: string) => ({
      task: {
        taskId,
        projectId: 'p1',
        status: 'HUMAN_REVIEW',
        createdAt: new Date().toISOString(),
      },
      result: null,
    })),
    submitHandoff: vi.fn(async (taskId: string, payload: HandoffRequest) => ({
      task: {
        taskId,
        projectId: 'p1',
        status: payload.decision === 'APPROVED' ? 'SUCCESS' : 'FAILED',
        handoffDecision: payload.decision,
        handoffOperator: payload.operator,
        handoffComment: payload.comment,
        handoffHandledAt: new Date().toISOString(),
        createdAt: new Date().toISOString(),
      },
      result: {
        riskScore: 0.2,
        needHumanReview: false,
      },
    })),
  }
})

vi.mock('../api/logs', () => ({
  fetchLogs: vi.fn(async () => []),
}))

function renderPage(taskId = 'task-1') {
  return render(
    <MemoryRouter initialEntries={[`/tasks/${taskId}`]}>
      <Routes>
        <Route path="/tasks/:taskId" element={<TaskDetailPage />} />
      </Routes>
    </MemoryRouter>,
  )
}

describe('TaskDetailPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    useTaskStore.getState().clear()
    useResultStore.getState().clear()
    useLogStore.getState().clear()
  })

  it('renders failed message for FAILED task', async () => {
    useTaskStore.getState().upsertTasks([
      {
        taskId: 'task-1',
        projectId: 'p1',
        status: 'FAILED',
        createdAt: new Date().toISOString(),
      },
    ])

    renderPage()

    expect(await screen.findByText('任务执行失败，请检查错误信息或重新触发任务。')).toBeInTheDocument()
  })

  it('submits handoff and updates to success status', async () => {
    useTaskStore.getState().upsertTasks([
      {
        taskId: 'task-1',
        projectId: 'p1',
        status: 'HUMAN_REVIEW',
        createdAt: new Date().toISOString(),
      },
    ])

    renderPage()

    fireEvent.change(await screen.findByLabelText('处理人'), { target: { value: 'alice' } })
    fireEvent.change(screen.getByLabelText('备注'), { target: { value: 'looks good' } })
    fireEvent.click(screen.getByText('提交复核决策'))

    await waitFor(() => {
      expect(useTaskStore.getState().tasks['task-1']?.status).toBe('SUCCESS')
      expect(useTaskStore.getState().tasks['task-1']?.handoffDecision).toBe('APPROVED')
    })
  })
})
