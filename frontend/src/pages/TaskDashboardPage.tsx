import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useTaskStore } from '../store/taskStore'
import { TaskStatusBadge } from '../components/TaskStatusBadge'

export function TaskDashboardPage() {
  const { tasks } = useTaskStore()
  const taskList = useMemo(() => Object.values(tasks), [tasks])

  return (
    <section className="page-shell">
      <div className="panel">
        <h2 className="page-title">任务查询</h2>
        <p className="page-desc">展示当前会话内已提交或轮询过的任务。点击任务 ID 可进入详情页。</p>
      </div>

      <div className="panel">
        {taskList.length === 0 ? (
          <div className="empty-state">暂无任务。请先在“提交审查”页面创建一个任务。</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>任务 ID</th>
                <th>状态</th>
                <th>项目</th>
                <th>PR 链接</th>
              </tr>
            </thead>
            <tbody>
              {taskList.map((task) => (
                <tr key={task.taskId}>
                  <td>
                    <Link to={`/tasks/${task.taskId}`}>{task.taskId}</Link>
                  </td>
                  <td>
                    <TaskStatusBadge status={task.status} />
                  </td>
                  <td>{task.projectId}</td>
                  <td>
                    {task.prLink ? (
                      <a href={task.prLink} target="_blank" rel="noreferrer">
                        查看 PR
                      </a>
                    ) : (
                      <span>-</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  )
}
