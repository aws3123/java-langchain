import type { ReviewLogEntry } from '../types/review'

interface LogsPanelProps {
  logs: ReviewLogEntry[]
}

export function LogsPanel({ logs }: LogsPanelProps) {
  if (!logs.length) {
    return <p>暂无日志</p>
  }

  return (
    <div className="logs-panel">
      <h4>LangGraph 节点日志</h4>
      <ol>
        {logs.map((log) => (
          <li key={`${log.node}-${log.timestamp}`}>
            <strong>{log.node}</strong> [{log.status}] - {log.durationMs}ms
            <div>输入：{log.inputSummary}</div>
            <div>输出：{log.outputSummary}</div>
            <div>时间：{log.timestamp}</div>
          </li>
        ))}
      </ol>
    </div>
  )
}
