import { useEffect, useState } from 'react'
import { useParams, Link } from 'react-router-dom'
import { getTaskResult, AnalysisResult } from '../api/client'
import ScoreGauge from '../components/ScoreGauge'

export default function ResultPage() {
  const { taskId } = useParams<{ taskId: string }>()
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!taskId) return
    const fetch = async () => {
      try {
        const data = await getTaskResult(taskId)
        setResult(data)
      } catch {
        // Poll until result is ready
        const timer = setTimeout(fetch, 2000)
        return () => clearTimeout(timer)
      }
      setLoading(false)
    }
    fetch()
  }, [taskId])

  if (loading && !result) {
    return (
      <div className="text-center py-20">
        <div className="text-4xl animate-bounce mb-4">⏳</div>
        <p className="text-gray-500">正在加载分析结果...</p>
      </div>
    )
  }

  if (error) {
    return <div className="text-center py-20 text-red-500">{error}</div>
  }

  if (!result) return null

  const verdictConfig = {
    BUY: { emoji: '✅', label: '推荐购买', color: 'text-green-600', bg: 'bg-green-50 border-green-200' },
    CONSIDER: { emoji: '🤔', label: '可以考虑', color: 'text-yellow-600', bg: 'bg-yellow-50 border-yellow-200' },
    SKIP: { emoji: '❌', label: '不推荐', color: 'text-red-600', bg: 'bg-red-50 border-red-200' },
  }

  const vc = verdictConfig[result.verdict || 'CONSIDER'] || verdictConfig.CONSIDER

  return (
    <div className="max-w-3xl mx-auto animate-fade-in">
      {/* Verdict Banner */}
      <div className={`card mb-6 border-2 ${vc.bg} text-center`}>
        <div className="text-5xl mb-2">{vc.emoji}</div>
        <h2 className={`text-2xl font-bold ${vc.color}`}>{vc.label}</h2>
        {result.overall_score && (
          <div className="mt-3">
            <span className="text-3xl font-bold text-gray-900">{result.overall_score}</span>
            <span className="text-gray-400 text-lg">/100 分</span>
          </div>
        )}
        {result.summary && (
          <p className="mt-3 text-gray-600 font-medium">{result.summary}</p>
        )}
      </div>

      {/* Product Info */}
      {result.product_title && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-700 mb-2">📦 商品信息</h3>
          <p className="text-gray-900 font-medium">{result.product_title}</p>
          <div className="flex gap-3 mt-2 text-sm text-gray-500">
            <span>平台：{result.platform || '未知'}</span>
            {result.price_analysis?.current_price && (
              <span>价格：¥{result.price_analysis.current_price}</span>
            )}
          </div>
        </div>
      )}

      {/* Dimension Scores */}
      {result.scores && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-700 mb-4">📊 各维度评分</h3>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
            <ScoreGauge label="评论可信度" score={result.scores.review_quality} icon="💬" />
            <ScoreGauge label="性价比" score={result.scores.price_value} icon="💰" />
            <ScoreGauge label="尺码匹配" score={result.scores.size_match} icon="📏" />
            <ScoreGauge label="店铺信誉" score={result.scores.seller_trust} icon="🏪" />
            <ScoreGauge label="风格匹配" score={result.scores.aesthetic_match} icon="✨" />
          </div>
        </div>
      )}

      {/* Review Analysis */}
      {result.review_analysis && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-700 mb-3">💬 评论分析</h3>
          <div className="grid grid-cols-3 gap-4 mb-4">
            <div className="text-center p-3 bg-gray-50 rounded-xl">
              <div className="text-2xl font-bold text-gray-900">{result.review_analysis.total_reviews}</div>
              <div className="text-xs text-gray-500">总评论数</div>
            </div>
            <div className="text-center p-3 bg-green-50 rounded-xl">
              <div className="text-2xl font-bold text-green-700">{result.review_analysis.genuine_ratio}%</div>
              <div className="text-xs text-gray-500">真实评论占比</div>
            </div>
            <div className="text-center p-3 bg-red-50 rounded-xl">
              <div className="text-2xl font-bold text-red-600">{result.review_analysis.fake_ratio}%</div>
              <div className="text-xs text-gray-500">疑似假评论</div>
            </div>
          </div>

          {result.review_analysis.pros.length > 0 && (
            <div className="mb-3">
              <span className="text-sm font-medium text-green-600">👍 优点：</span>
              <div className="flex flex-wrap gap-1 mt-1">
                {result.review_analysis.pros.map((p, i) => (
                  <span key={i} className="badge bg-green-50 text-green-700 text-xs">{p}</span>
                ))}
              </div>
            </div>
          )}
          {result.review_analysis.cons.length > 0 && (
            <div>
              <span className="text-sm font-medium text-red-600">👎 缺点：</span>
              <div className="flex flex-wrap gap-1 mt-1">
                {result.review_analysis.cons.map((c, i) => (
                  <span key={i} className="badge bg-red-50 text-red-700 text-xs">{c}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Price Analysis */}
      {result.price_analysis && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-700 mb-3">💰 价格分析</h3>
          <p className="text-gray-600 mb-2">{result.price_analysis.assessment}</p>
          {result.price_analysis.current_price && (
            <div className="flex gap-4 text-sm text-gray-500">
              <span>当前价：¥{result.price_analysis.current_price}</span>
              {result.price_analysis.original_price && (
                <span>原价：¥{result.price_analysis.original_price}</span>
              )}
              {result.price_analysis.discount_rate !== null && (
                <span className="text-brand-600 font-medium">
                  折扣：{result.price_analysis.discount_rate}%
                </span>
              )}
            </div>
          )}
        </div>
      )}

      {/* Size Recommendation */}
      {result.size_recommendation && (
        <div className="card mb-6">
          <h3 className="font-semibold text-gray-700 mb-3">📏 尺码推荐</h3>
          {result.size_recommendation.recommended_size && (
            <div className="text-center p-4 bg-brand-50 rounded-xl mb-3">
              <div className="text-3xl font-bold text-brand-700">
                {result.size_recommendation.recommended_size}
              </div>
              <div className="text-sm text-brand-600">推荐尺码</div>
            </div>
          )}
          <p className="text-gray-600 text-sm">{result.size_recommendation.reasoning}</p>
          {result.size_recommendation.warnings?.length > 0 && (
            <div className="mt-3 space-y-1">
              {result.size_recommendation.warnings.map((w, i) => (
                <div key={i} className="text-sm text-yellow-700 bg-yellow-50 px-3 py-1 rounded-lg">
                  ⚠️ {w}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Reasoning & Risks */}
      <div className="card mb-6">
        <h3 className="font-semibold text-gray-700 mb-3">🤖 AI 分析详情</h3>
        <p className="text-gray-600 leading-relaxed">{result.reasoning || '暂无详细分析'}</p>
        {result.risks?.length > 0 && (
          <div className="mt-4">
            <h4 className="text-sm font-medium text-red-600 mb-2">⚠️ 风险提示</h4>
            <ul className="space-y-1">
              {result.risks.map((r, i) => (
                <li key={i} className="text-sm text-red-700 bg-red-50 px-3 py-1.5 rounded-lg">• {r}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* Actions */}
      <div className="flex gap-3 justify-center">
        <Link to="/" className="btn-outline">🔍 分析新商品</Link>
        <Link to="/history" className="btn-outline">📋 查看历史</Link>
      </div>
    </div>
  )
}
