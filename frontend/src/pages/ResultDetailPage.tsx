import { useParams } from 'react-router-dom'
import { selectResult, useResultStore } from '../store/resultStore'
import { ReviewResultCard } from '../components/ReviewResultCard'

export function ResultDetailPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const result = useResultStore((state) => (taskId ? selectResult(taskId)(state) : undefined))

  if (!taskId) {
    return <p>缺少 taskId</p>
  }

  if (!result) {
    return <p>暂无结果，请等待任务完成</p>
  }

  return (
    <div>
      <h2>任务 {taskId} 的审查结果</h2>
      <ReviewResultCard result={result} />
    </div>
  )
}
