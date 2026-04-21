import { useNavigate } from 'react-router-dom'
import { ReviewSubmitForm } from '../components/ReviewSubmitForm'

export function SubmitPage() {
  const navigate = useNavigate()

  function handleSubmitted({ mode, taskId }: { mode: 'sync' | 'async'; taskId?: string }) {
    if (mode === 'async' && taskId) {
      navigate(`/tasks/${taskId}`)
    }
  }

  return (
    <section className="page-shell">
      <div className="panel">
        <h2 className="page-title">提交 PR 进行审查</h2>
        <p className="page-desc">支持同步与异步两种模式，异步任务可在任务详情页持续追踪状态。</p>
      </div>
      <div className="panel">
        <ReviewSubmitForm onSubmitted={handleSubmitted} />
      </div>
    </section>
  )
}
