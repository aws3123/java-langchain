import { render, screen, fireEvent, waitFor } from '@testing-library/react'
import { ReviewSubmitForm } from '../components/ReviewSubmitForm'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { getLastAsyncReviewRequest, resetCapturedRequests } from './msw/handlers'

const queryClient = new QueryClient()

describe('ReviewSubmitForm', () => {
  beforeEach(() => {
    resetCapturedRequests()
    vi.stubEnv('VITE_API_KEY', 'test-api-key')
  })

  it('submits async request with backend payload mapping and api key header', async () => {
    const onSubmitted = vi.fn()
    render(
      <QueryClientProvider client={queryClient}>
        <ReviewSubmitForm onSubmitted={onSubmitted} />
      </QueryClientProvider>,
    )

    fireEvent.change(screen.getByLabelText('项目 ID'), { target: { value: 'project-x' } })
    fireEvent.change(screen.getByLabelText('项目名称'), { target: { value: 'Project X' } })
    fireEvent.change(screen.getByLabelText('PR 链接'), { target: { value: 'https://example.com/pr/1' } })
    fireEvent.change(screen.getByLabelText('Diff 内容'), { target: { value: 'diff' } })
    fireEvent.click(screen.getByLabelText('异步审查（返回 taskId 后轮询）'))

    fireEvent.click(screen.getByText('提交审查'))

    await waitFor(() => {
      expect(onSubmitted).toHaveBeenCalledWith({ mode: 'async', taskId: 'task_mock_1' })
    })

    const captured = getLastAsyncReviewRequest()
    expect(captured).not.toBeNull()
    expect(captured).toMatchObject({
      projectId: 'project-x',
      projectName: 'Project X',
      prUrl: 'https://example.com/pr/1',
      diffContent: 'diff',
      mode: 'ASYNC',
      apiKeyHeader: 'test-api-key',
    })

    expect(screen.getByText(/Trace ID:/)).toBeInTheDocument()
  })
})
