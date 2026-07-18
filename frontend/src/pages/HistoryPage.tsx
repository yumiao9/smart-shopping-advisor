import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getHistory } from '../api/client'

interface HistoryItem {
  id: string
  task_id: string
  verdict: string
  overall_score: number
  summary: string
  risks: string[]
  created_at: string
}

export default function HistoryPage() {
  const [history, setHistory] = useState<HistoryItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getHistory(undefined, 50)
      .then(data => setHistory(data.history || []))
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [])

  const verdictBadge = (v: string) => {
    switch (v) {
      case 'BUY': return <span className="badge-success">✅ 推荐</span>
      case 'CONSIDER': return <span className="badge-warning">🤔 考虑</span>
      case 'SKIP': return <span className="badge-danger">❌ 不推荐</span>
      default: return <span className="badge-info">⏳ 未知</span>
    }
  }

  return (
    <div className="max-w-3xl mx-auto animate-fade-in">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">📋 分析历史</h1>

      {loading ? (
        <div className="text-center py-20 text-gray-400">加载中...</div>
      ) : history.length === 0 ? (
        <div className="card text-center py-12">
          <div className="text-5xl mb-4">🔍</div>
          <h3 className="text-lg font-medium text-gray-700 mb-2">暂无分析记录</h3>
          <p className="text-gray-400 mb-4">开始分析你的第一个商品吧！</p>
          <Link to="/" className="btn-primary inline-block">去分析商品</Link>
        </div>
      ) : (
        <div className="space-y-4">
          {history.map(item => (
            <Link
              key={item.id}
              to={`/result/${item.task_id}`}
              className="card block hover:shadow-md transition-shadow"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  {verdictBadge(item.verdict)}
                  <div>
                    <div className="font-medium text-gray-900">
                      {item.summary || '商品分析'}
                    </div>
                    {item.risks?.length > 0 && (
                      <div className="text-xs text-red-500 mt-1">
                        ⚠️ {item.risks[0]}
                      </div>
                    )}
                  </div>
                </div>
                <div className="text-right">
                  {item.overall_score != null && (
                    <div className="text-lg font-bold text-gray-900">{item.overall_score} 分</div>
                  )}
                  <div className="text-xs text-gray-400">
                    {item.created_at ? new Date(item.created_at).toLocaleDateString('zh-CN') : ''}
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  )
}
