import type { ReviewTaskStatus } from '../store/status'
import { statusLabelMap } from '../store/status'

interface TaskStatusBadgeProps {
  status: ReviewTaskStatus
}

export function TaskStatusBadge({ status }: TaskStatusBadgeProps) {
  return <span className={`status-badge status-${status.toLowerCase()}`}>{statusLabelMap[status]}</span>
}
