import type { ReviewResult } from '../types/review'
import { ReportDownloadButton } from './ReportDownloadButton'

interface ReviewResultCardProps {
  result: ReviewResult
}

export function ReviewResultCard({ result }: ReviewResultCardProps) {
  const score = Number.isFinite(result.riskScore) ? result.riskScore : 0

  return (
    <div className="result-card">
      <h3>审查结果</h3>
      <div className="risk-score">
        <span>风险评分</span>
        <strong>{score.toFixed(2)}</strong>
      </div>
      {result.needHumanReview && <span className="risk-flag need-review">需要人工复核</span>}

      {result.riskSummary && <p>{result.riskSummary}</p>}

      <h4>风险维度</h4>
      {!result.riskBreakdown.length ? (
        <div className="empty-state">暂无维度细分数据</div>
      ) : (
        <ul className="risk-breakdown">
          {result.riskBreakdown.map((item) => {
            const safeScore = Math.max(0, Math.min(1, item.score))
            return (
              <li key={item.dimension} className="risk-item">
                <div className="risk-item-row">
                  <strong>{item.dimension}</strong>
                  <span>{item.score}</span>
                </div>
                <div className="risk-bar">
                  <div className="risk-bar-fill" style={{ width: `${safeScore * 100}%` }} />
                </div>
                <p>{item.description}</p>
              </li>
            )
          })}
        </ul>
      )}

      <ReportDownloadButton reportUrl={result.reportUrl} />
    </div>
  )
}
