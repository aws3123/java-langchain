import type { ReviewTaskStatus } from '../store/status'
import type {
  HandoffDecision,
  HandoffRequest,
  ReviewResult,
  ReviewTask,
  TaskDetailResponse,
} from '../types/review'
import { http } from './client'

function isHandoffDecision(value?: string): value is HandoffDecision {
  return value === 'APPROVED' || value === 'REJECTED' || value === 'CHANGES_REQUESTED'
}

function mapStatus(status?: string, fallback: ReviewTaskStatus = 'PENDING'): ReviewTaskStatus {
  if (!status) {
    return fallback
  }

  if (status === 'QUEUED') return 'QUEUED'
  if (status === 'PENDING') return 'PENDING'
  if (status === 'PROCESSING') return 'PROCESSING'
  if (status === 'SUCCESS') return 'SUCCESS'
  if (status === 'FAILED') return 'FAILED'
  if (status === 'HUMAN_REVIEW') return 'HUMAN_REVIEW'

  return fallback
}

function mapMode(mode?: string): ReviewTask['mode'] {
  if (!mode) return undefined
  const normalized = mode.toLowerCase()
  if (normalized === 'sync' || normalized === 'async') {
    return normalized
  }
  return undefined
}

export function toReviewTaskFromDetail(
  detail: TaskDetailResponse,
  fallbackTaskId: string,
  previous?: ReviewTask,
): ReviewTask {
  const task = detail.task
  const taskId = task.taskId ?? previous?.taskId ?? fallbackTaskId

  return {
    taskId,
    projectId: task.projectId ?? previous?.projectId ?? '',
    projectName: task.projectName ?? previous?.projectName,
    prLink: previous?.prLink,
    diffContent: previous?.diffContent,
    mode: mapMode(task.mode) ?? previous?.mode,
    status: mapStatus(task.status, previous?.status ?? 'PENDING'),
    createdAt: task.createdAt ?? previous?.createdAt ?? new Date().toISOString(),
    updatedAt: task.updatedAt ?? previous?.updatedAt,
    handoffDecision: isHandoffDecision(task.handoffDecision) ? task.handoffDecision : previous?.handoffDecision,
    handoffOperator: task.handoffOperator ?? previous?.handoffOperator,
    handoffComment: task.handoffComment ?? previous?.handoffComment,
    handoffHandledAt: task.handoffHandledAt ?? previous?.handoffHandledAt,
  }
}

export function toReviewResultFromDetail(detail: TaskDetailResponse, fallbackTaskId: string): ReviewResult | undefined {
  if (!detail.result) {
    return undefined
  }

  return {
    taskId: detail.task.taskId ?? fallbackTaskId,
    riskScore: detail.result.riskScore ?? 0,
    riskBreakdown: [],
    needHumanReview: detail.result.needHumanReview ?? false,
    riskSummary: detail.result.riskSummary,
    errorCode: detail.result.errorCode,
    errorMessage: detail.result.errorMessage,
  }
}

export function fetchTask(taskId: string, traceId?: string) {
  return http<TaskDetailResponse>(`/api/review/tasks/${taskId}`, { traceId })
}

export function submitHandoff(taskId: string, payload: HandoffRequest, traceId?: string) {
  return http<TaskDetailResponse>(`/api/review/handoff/${taskId}`, {
    method: 'POST',
    body: JSON.stringify(payload),
    traceId,
  })
}
