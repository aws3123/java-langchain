import { http, HttpResponse } from 'msw'

export interface CapturedAsyncReviewRequest {
  projectId: string
  projectName: string
  prUrl: string
  diffContent: string
  mode: 'ASYNC' | 'SYNC'
  apiKeyHeader?: string | null
}

export interface CapturedLogRequest {
  taskId: string
  traceId?: string | null
}

let lastAsyncReviewRequest: CapturedAsyncReviewRequest | null = null
let lastLogRequest: CapturedLogRequest | null = null

export function getLastAsyncReviewRequest() {
  return lastAsyncReviewRequest
}

export function getLastLogRequest() {
  return lastLogRequest
}

export function resetCapturedRequests() {
  lastAsyncReviewRequest = null
  lastLogRequest = null
}

export const handlers = [
  http.post('/api/review/async', async ({ request }) => {
    const body = (await request.json()) as Omit<CapturedAsyncReviewRequest, 'apiKeyHeader'>
    lastAsyncReviewRequest = {
      ...body,
      apiKeyHeader: request.headers.get('X-API-Key'),
    }

    return HttpResponse.json({ taskId: 'task_mock_1', status: 'QUEUED' })
  }),

  http.post('/api/review/sync', async () => {
    return HttpResponse.json({
      taskId: 'task_sync_1',
      riskScore: 0.27,
      riskSummary: 'mock summary',
      needHumanReview: false,
      details: ['mock detail'],
    })
  }),

  http.get('/api/review/tasks/:taskId', async ({ params }) => {
    return HttpResponse.json({
      task: {
        taskId: String(params.taskId),
        projectId: 'project-x',
        projectName: 'Project X',
        status: 'SUCCESS',
        mode: 'ASYNC',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
      result: {
        riskScore: 0.2,
        riskSummary: 'task detail mock',
        needHumanReview: false,
      },
    })
  }),

  http.get('/api/review/logs/:taskId', async ({ params, request }) => {
    lastLogRequest = {
      taskId: String(params.taskId),
      traceId: request.headers.get('X-Trace-Id'),
    }

    return HttpResponse.json([
      {
        node: 'diff',
        status: 'SUCCESS',
        durationMs: 12,
        input: 'input mock',
        output: 'output mock',
        timestamp: '2026-04-18T00:00:00.000Z',
      },
    ])
  }),

  http.post('/api/review/handoff/:taskId', async ({ params, request }) => {
    const payload = (await request.json()) as { decision: string; operator?: string; comment?: string }

    return HttpResponse.json({
      task: {
        taskId: String(params.taskId),
        projectId: 'project-x',
        projectName: 'Project X',
        status: payload.decision === 'APPROVED' ? 'SUCCESS' : 'FAILED',
        mode: 'ASYNC',
        handoffDecision: payload.decision,
        handoffOperator: payload.operator,
        handoffComment: payload.comment,
        handoffHandledAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      },
      result: {
        riskScore: 0.2,
        riskSummary: 'handoff mock',
        needHumanReview: false,
      },
    })
  }),
]
