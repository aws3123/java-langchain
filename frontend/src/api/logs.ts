import type { ReviewLogEntry } from '../types/review'
import { http } from './client'

const LOGS_ENDPOINT = '/api/review/logs'

interface BackendReviewLogEntry {
  node: string
  status: string
  durationMs?: number
  input?: string
  output?: string
  message?: string
  timestamp: string
}

function toReviewLogEntry(entry: BackendReviewLogEntry): ReviewLogEntry {
  const normalizedStatus = entry.status === 'FAILED' || entry.status === 'RETRIED' ? entry.status : 'SUCCESS'
  const detail = entry.message ?? ''

  return {
    node: entry.node,
    status: normalizedStatus,
    durationMs: entry.durationMs ?? 0,
    inputSummary: entry.input ?? detail,
    outputSummary: entry.output ?? detail,
    timestamp: entry.timestamp,
  }
}

export async function fetchLogs(taskId: string, traceId?: string): Promise<ReviewLogEntry[]> {
  const response = await http<BackendReviewLogEntry[]>(`${LOGS_ENDPOINT}/${taskId}`, { traceId })
  return response.map(toReviewLogEntry)
}
