import { Routes, Route, Link, useLocation } from 'react-router-dom'
import AnalyzePage from './pages/AnalyzePage'
import ResultPage from './pages/ResultPage'
import ProfilePage from './pages/ProfilePage'
import HistoryPage from './pages/HistoryPage'

const NAV_ITEMS = [
  { path: '/', label: '🔍 分析商品', icon: '🔍' },
  { path: '/profile', label: '👤 我的画像', icon: '👤' },
  { path: '/history', label: '📋 历史记录', icon: '📋' },
]

function App() {
  const location = useLocation()

  return (
    <div className="min-h-screen flex flex-col">
      {/* Header */}
      <header className="bg-white border-b border-gray-100 sticky top-0 z-50">
        <div className="max-w-5xl mx-auto px-4 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 text-xl font-bold text-brand-700">
            <span className="text-2xl">🛒</span>
            <span>智购助手</span>
            <span className="text-xs bg-brand-100 text-brand-600 px-2 py-0.5 rounded-full">AI</span>
          </Link>
          <nav className="flex gap-1">
            {NAV_ITEMS.map(item => (
              <Link
                key={item.path}
                to={item.path}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                  location.pathname === item.path
                    ? 'bg-brand-50 text-brand-700'
                    : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
                }`}
              >
                {item.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>

      {/* Main */}
      <main className="flex-1 max-w-5xl mx-auto px-4 py-8 w-full">
        <Routes>
          <Route path="/" element={<AnalyzePage />} />
          <Route path="/result/:taskId" element={<ResultPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/history" element={<HistoryPage />} />
        </Routes>
      </main>

      {/* Footer */}
      <footer className="bg-white border-t border-gray-100 py-6 text-center text-sm text-gray-400">
        <p>智购助手 — AI 驱动购物决策 | 数据仅供参考，最终决策由您把握</p>
      </footer>
    </div>
  )
}

export default App
