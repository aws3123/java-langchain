import type {
  BackendReviewAsyncResponse,
  BackendReviewSyncRequest,
  BackendReviewSyncResponse,
  ReviewResult,
  ReviewTaskPayload,
} from '../types/review'
import { http } from './client'

const SYNC_ENDPOINT = '/api/review/sync'
const ASYNC_ENDPOINT = '/api/review/async'

function toBackendMode(mode: ReviewTaskPayload['mode']): BackendReviewSyncRequest['mode'] {
  return mode === 'sync' ? 'SYNC' : 'ASYNC'
}

function toBackendPayload(payload: ReviewTaskPayload): BackendReviewSyncRequest {
  return {
    projectId: payload.projectId,
    projectName: payload.projectName,
    prUrl: payload.prLink,
    diffContent: payload.diffContent,
    mode: toBackendMode(payload.mode),
  }
}

function toReviewResult(payload: BackendReviewSyncResponse): ReviewResult {
  return {
    taskId: payload.taskId,
    riskScore: payload.riskScore,
    riskBreakdown: [],
    needHumanReview: payload.needHumanReview,
    riskSummary: payload.riskSummary,
    details: payload.details,
  }
}

export async function submitSync(payload: ReviewTaskPayload, traceId?: string) {
  const response = await http<BackendReviewSyncResponse>(SYNC_ENDPOINT, {
    method: 'POST',
    body: JSON.stringify(toBackendPayload(payload)),
    traceId,
  })
  return toReviewResult(response)
}

export function submitAsync(payload: ReviewTaskPayload, traceId?: string) {
  return http<BackendReviewAsyncResponse>(ASYNC_ENDPOINT, {
    method: 'POST',
    body: JSON.stringify(toBackendPayload(payload)),
    traceId,
  })
}
