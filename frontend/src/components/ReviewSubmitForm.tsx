import { useState } from 'react'
import type { ReviewTaskPayload } from '../types/review'
import { useReviewSubmission, type SubmissionMode } from '../hooks/useReviewSubmission'
import { useTaskStore } from '../store/taskStore'

interface ReviewSubmitFormProps {
  onSubmitted?: (options: { mode: SubmissionMode; taskId?: string }) => void
}

const defaultPayload: ReviewTaskPayload = {
  projectId: '',
  projectName: '',
  prLink: '',
  diffContent: '',
  mode: 'sync',
}

export function ReviewSubmitForm({ onSubmitted }: ReviewSubmitFormProps) {
  const [payload, setPayload] = useState(defaultPayload)
  const [mode, setMode] = useState<SubmissionMode>('sync')
  const [validationError, setValidationError] = useState<string | null>(null)
  const { submit, loading, error, traceId } = useReviewSubmission({
    onSyncResult: () => {
      onSubmitted?.({ mode: 'sync' })
    },
    onAsyncTaskId: (taskId) => {
      onSubmitted?.({ mode: 'async', taskId })
    },
  })
  const upsertTasks = useTaskStore((state) => state.upsertTasks)

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    if (!payload.projectId || !payload.projectName || !payload.prLink || !payload.diffContent) {
      setValidationError('请完整填写项目 ID、项目名称、PR 链接与 Diff 内容')
      return
    }
    setValidationError(null)

    const result = await submit(payload, mode)
    if (mode === 'async' && typeof result === 'string') {
      upsertTasks([
        {
          ...payload,
          taskId: result,
          status: 'QUEUED',
          createdAt: new Date().toISOString(),
        },
      ])
    }
  }

  function handleChange<T extends keyof ReviewTaskPayload>(key: T, value: ReviewTaskPayload[T]) {
    setPayload((prev) => ({ ...prev, [key]: value }))
  }

  return (
    <form className="submit-form" onSubmit={handleSubmit}>
      <div className="submit-grid">
        <div className="field">
          <label htmlFor="projectId">项目 ID</label>
          <input
            id="projectId"
            value={payload.projectId}
            onChange={(e) => handleChange('projectId', e.target.value)}
            placeholder="project-alpha"
          />
        </div>
        <div className="field">
          <label htmlFor="projectName">项目名称</label>
          <input
            id="projectName"
            value={payload.projectName}
            onChange={(e) => handleChange('projectName', e.target.value)}
            placeholder="Project Alpha"
          />
        </div>
        <div className="field">
          <label htmlFor="prLink">PR 链接</label>
          <input
            id="prLink"
            value={payload.prLink}
            onChange={(e) => handleChange('prLink', e.target.value)}
            placeholder="https://git.example.com/..."
          />
        </div>
      </div>
      <div className="field">
        <label htmlFor="diffContent">Diff 内容</label>
        <textarea
          id="diffContent"
          value={payload.diffContent}
          onChange={(e) => handleChange('diffContent', e.target.value)}
          rows={10}
          placeholder="@@ -1 +1 @@ ..."
        />
      </div>
      <div className="mode-toggle">
        <label>
          <input
            type="radio"
            name="mode"
            value="sync"
            checked={mode === 'sync'}
            onChange={() => setMode('sync')}
          />
          同步审查（立即返回结果）
        </label>
        <label>
          <input
            type="radio"
            name="mode"
            value="async"
            checked={mode === 'async'}
            onChange={() => setMode('async')}
          />
          异步审查（返回 taskId 后轮询）
        </label>
      </div>
      <div className="submit-actions">
        <button type="submit" disabled={loading}>
          {loading ? '提交中…' : '提交审查'}
        </button>
        <p className="trace-text">Trace ID: {traceId}</p>
      </div>
      {validationError && <p className="error-text">{validationError}</p>}
      {error && <p className="error-text">{error}</p>}
    </form>
  )
}
