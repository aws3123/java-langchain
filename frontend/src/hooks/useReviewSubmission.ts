import { useState } from 'react'
import type { ReviewTaskPayload, ReviewResult } from '../types/review'
import { submitAsync, submitSync } from '../api/review'
import { getOrCreateTraceId } from '../utils/trace'

export type SubmissionMode = 'sync' | 'async'

interface UseReviewSubmissionOptions {
  onSyncResult?: (result: ReviewResult) => void
  onAsyncTaskId?: (taskId: string) => void
}

export function useReviewSubmission(options: UseReviewSubmissionOptions = {}) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const traceId = getOrCreateTraceId()

  async function submit(payload: ReviewTaskPayload, mode: SubmissionMode) {
    try {
      setError(null)
      setLoading(true)
      const finalPayload: ReviewTaskPayload = { ...payload, mode }

      if (mode === 'sync') {
        const result = await submitSync(finalPayload, traceId)
        options.onSyncResult?.(result)
        return result
      }

      const asyncResponse = await submitAsync(finalPayload, traceId)
      options.onAsyncTaskId?.(asyncResponse.taskId)
      return asyncResponse.taskId
    } catch (err) {
      setError(err instanceof Error ? err.message : '提交失败')
      throw err
    } finally {
      setLoading(false)
    }
  }

  return { submit, loading, error, traceId }
}
