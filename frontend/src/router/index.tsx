import { createBrowserRouter } from 'react-router-dom'
import App from '../App'
import { SubmitPage } from '../pages/SubmitPage'
import { TaskDashboardPage } from '../pages/TaskDashboardPage'
import { ResultDetailPage } from '../pages/ResultDetailPage'
import { TaskDetailPage } from '../pages/TaskDetailPage'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <App />,
    children: [
      { index: true, element: <SubmitPage /> },
      { path: 'tasks', element: <TaskDashboardPage /> },
      { path: 'tasks/:taskId', element: <TaskDetailPage /> },
      { path: 'results/:taskId', element: <ResultDetailPage /> },
    ],
  },
])
