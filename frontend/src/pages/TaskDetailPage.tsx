import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'
import { fetchLogs } from '../api/logs'
import { fetchTask, submitHandoff, toReviewResultFromDetail, toReviewTaskFromDetail } from '../api/task'
import { LogsPanel } from '../components/LogsPanel'
import { ReviewResultCard } from '../components/ReviewResultCard'
import { TaskStatusBadge } from '../components/TaskStatusBadge'
import { useTaskPolling } from '../hooks/useTaskPolling'
import { selectLogs, useLogStore } from '../store/logStore'
import { selectResult, useResultStore } from '../store/resultStore'
import type { ReviewTaskStatus } from '../store/status'
import { selectTask, useTaskStore } from '../store/taskStore'
import type { HandoffDecision } from '../types/review'
import { getOrCreateTraceId } from '../utils/trace'

const timelineSteps = [
  { key: 'PENDING', label: '排队中' },
  { key: 'PROCESSING', label: '处理中' },
  { key: 'HUMAN_REVIEW', label: '人工复核' },
  { key: 'SUCCESS', label: '完成' },
] as const

function normalizeStatus(status?: ReviewTaskStatus) {
  if (!status) return 'PENDING'
  if (status === 'QUEUED') return 'PENDING'
  if (status === 'NEED_REVIEW') return 'HUMAN_REVIEW'
  if (status === 'SUCCEEDED') return 'SUCCESS'
  return status
}

function getStepIndex(status?: ReviewTaskStatus) {
  const normalized = normalizeStatus(status)
  const index = timelineSteps.findIndex((step) => step.key === normalized)
  if (index >= 0) {
    return index
  }
  if (normalized === 'FAILED') {
    return 1
  }
  return 0
}

export function TaskDetailPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const traceId = getOrCreateTraceId()
  const task = useTaskStore((state) => (taskId ? selectTask(taskId)(state) : undefined))
  const result = useResultStore((state) => (taskId ? selectResult(taskId)(state) : undefined))
  const logs = useLogStore((state) => (taskId ? selectLogs(taskId)(state) : []))
  const upsertTasks = useTaskStore((state) => state.upsertTasks)
  const setResult = useResultStore((state) => state.setResult)
  const setLogs = useLogStore((state) => state.setLogs)

  const [decision, setDecision] = useState<HandoffDecision>('APPROVED')
  const [operator, setOperator] = useState('')
  const [comment, setComment] = useState('')
  const [submittingHandoff, setSubmittingHandoff] = useState(false)
  const [handoffError, setHandoffError] = useState<string | null>(null)

  useTaskPolling(taskId ?? null, traceId)

  useEffect(() => {
    if (taskId && !task) {
      fetchTask(taskId, traceId)
        .then((detail) => {
          const mappedTask = toReviewTaskFromDetail(detail, taskId)
          upsertTasks([mappedTask])
          const mappedResult = toReviewResultFromDetail(detail, taskId)
          if (mappedResult) {
            setResult(mappedResult)
          }
        })
        .catch(() => {
          // 页面留空态，不阻断渲染
        })
    }
  }, [taskId, traceId, task, upsertTasks, setResult])

  useEffect(() => {
    if (!taskId) {
      return
    }

    fetchLogs(taskId, traceId)
      .then((entries) => {
        setLogs(taskId, entries)
      })
      .catch(() => {
        setLogs(taskId, [])
      })
  }, [taskId, traceId, setLogs])

  const currentStepIndex = useMemo(() => getStepIndex(task?.status), [task?.status])
  const isHumanReview = task?.status === 'HUMAN_REVIEW' || task?.status === 'NEED_REVIEW'

  async function handleHandoffSubmit(event: React.FormEvent) {
    event.preventDefault()
    if (!taskId || !task) {
      return
    }

    try {
      setSubmittingHandoff(true)
      setHandoffError(null)
      const response = await submitHandoff(
        taskId,
        {
          decision,
          operator: operator || undefined,
          comment: comment || undefined,
        },
        traceId,
      )

      const mappedTask = toReviewTaskFromDetail(response, taskId, task)
      upsertTasks([mappedTask])

      const mappedResult = toReviewResultFromDetail(response, taskId)
      if (mappedResult) {
        setResult(mappedResult)
      }

      setComment('')
    } catch (error) {
      setHandoffError(error instanceof Error ? error.message : '提交人工复核失败')
    } finally {
      setSubmittingHandoff(false)
    }
  }

  if (!taskId) {
    return <p className="error-text">缺少 taskId</p>
  }

  return (
    <section className="page-shell">
      <div className="panel">
        <h2 className="page-title">任务详情</h2>
        <p className="page-desc">Task ID: {taskId}</p>
      </div>

      <div className="panel task-overview">
        {task ? (
          <>
            <TaskStatusBadge status={task.status} />

            <ol className="status-timeline">
              {timelineSteps.map((step, index) => {
                const isDone = index <= currentStepIndex
                const isCurrent = index === currentStepIndex
                return (
                  <li key={step.key} className={`timeline-item${isDone ? ' done' : ''}${isCurrent ? ' current' : ''}`}>
                    <span className="timeline-dot" />
                    <span>{step.label}</span>
                  </li>
                )
              })}
            </ol>

            {task.status === 'FAILED' && <p className="error-text">任务执行失败，请检查错误信息或重新触发任务。</p>}

            <div className="task-meta">
              <div className="task-meta-item">
                <strong>项目 ID</strong>
                <span>{task.projectId}</span>
              </div>
              <div className="task-meta-item">
                <strong>创建时间</strong>
                <span>{new Date(task.createdAt).toLocaleString()}</span>
              </div>
              <div className="task-meta-item" style={{ gridColumn: '1 / -1' }}>
                <strong>PR 链接</strong>
                {task.prLink ? (
                  <a href={task.prLink} target="_blank" rel="noreferrer">
                    {task.prLink}
                  </a>
                ) : (
                  <span>暂无</span>
                )}
              </div>
            </div>
          </>
        ) : (
          <div className="empty-state">正在加载任务信息…</div>
        )}
      </div>

      {isHumanReview && task && (
        <div className="panel handoff-panel">
          <h3>人工复核决策</h3>
          <p className="page-desc">当前任务已进入人工复核环节，请提交最终决策。</p>

          <form className="handoff-form" onSubmit={handleHandoffSubmit}>
            <div className="field">
              <label htmlFor="decision">决策</label>
              <select
                id="decision"
                value={decision}
                onChange={(e) => setDecision(e.target.value as HandoffDecision)}
              >
                <option value="APPROVED">APPROVED（通过）</option>
                <option value="REJECTED">REJECTED（拒绝）</option>
                <option value="CHANGES_REQUESTED">CHANGES_REQUESTED（要求修改）</option>
              </select>
            </div>

            <div className="field">
              <label htmlFor="operator">处理人</label>
              <input
                id="operator"
                value={operator}
                onChange={(e) => setOperator(e.target.value)}
                placeholder="例如：alice"
              />
            </div>

            <div className="field">
              <label htmlFor="comment">备注</label>
              <textarea
                id="comment"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="补充复核说明（可选）"
                rows={4}
              />
            </div>

            <div className="submit-actions">
              <button type="submit" disabled={submittingHandoff}>
                {submittingHandoff ? '提交中…' : '提交复核决策'}
              </button>
              <p className="trace-text">Trace ID: {traceId}</p>
            </div>
          </form>

          {handoffError && <p className="error-text">{handoffError}</p>}

          {task.handoffDecision && (
            <div className="handoff-summary">
              <h4>最近一次复核记录</h4>
              <p>
                <strong>决策：</strong>
                {task.handoffDecision}
              </p>
              {task.handoffOperator && (
                <p>
                  <strong>处理人：</strong>
                  {task.handoffOperator}
                </p>
              )}
              {task.handoffComment && (
                <p>
                  <strong>备注：</strong>
                  {task.handoffComment}
                </p>
              )}
              {task.handoffHandledAt && (
                <p>
                  <strong>处理时间：</strong>
                  {new Date(task.handoffHandledAt).toLocaleString()}
                </p>
              )}
            </div>
          )}
        </div>
      )}

      {result ? (
        <div className="panel">
          <ReviewResultCard result={result} />
        </div>
      ) : (
        <div className="panel">
          <div className="empty-state">暂无审查结果，请等待任务完成。</div>
        </div>
      )}

      <div className="panel">
        <LogsPanel logs={logs} />
      </div>
    </section>
  )
}
