import { Link, Outlet } from 'react-router-dom'
import './App.css'

function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <h1>AI Code Review Sentinel</h1>
          <p>面向 Java/Python 协同链路的代码审查控制台</p>
        </div>
        <nav className="app-nav">
          <Link className="nav-link" to="/">
            提交审查
          </Link>
          <Link className="nav-link" to="/tasks">
            任务查询
          </Link>
        </nav>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  )
}

export default App
