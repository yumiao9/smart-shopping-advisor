import { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { startAnalysis, createProgressSocket, AnalysisResult } from '../api/client'

type Step = {
  key: string
  label: string
  emoji: string
}

const PIPELINE_STEPS: Step[] = [
  { key: 'FETCHING_PRODUCT', label: '获取商品信息', emoji: '📦' },
  { key: 'FETCHING_REVIEWS', label: '读取商品评论', emoji: '💬' },
  { key: 'ANALYZING_REVIEWS', label: '分析评论真实性', emoji: '🔍' },
  { key: 'COMPARING_PRICES', label: '价格分析对比', emoji: '💰' },
  { key: 'COMPUTING_SIZE', label: '尺码匹配计算', emoji: '📏' },
  { key: 'GENERATING_RECOMMENDATION', label: 'AI 生成建议', emoji: '🤖' },
]

export default function AnalyzePage() {
  const [url, setUrl] = useState('')
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [taskId, setTaskId] = useState<string | null>(null)
  const [status, setStatus] = useState('')
  const [progress, setProgress] = useState(0)
  const [currentStep, setCurrentStep] = useState('')
  const [error, setError] = useState('')
  const wsRef = useRef<WebSocket | null>(null)
  const navigate = useNavigate()

  useEffect(() => {
    return () => {
      wsRef.current?.close()
    }
  }, [])

  const handleSubmit = async () => {
    if (!url.trim()) return
    setError('')
    setIsAnalyzing(true)
    setProgress(0)

    try {
      const result = await startAnalysis({ product_url: url.trim() })
      setTaskId(result.task_id)

      // Connect WebSocket for progress
      const ws = createProgressSocket(result.task_id, (data) => {
        setStatus(data.status)
        setProgress(data.progress || 0)
        setCurrentStep(data.current_step || '')

        if (data.status === 'DONE') {
          ws.close()
          setIsAnalyzing(false)
          // Navigate to result page
          setTimeout(() => {
            navigate(`/result/${result.task_id}`)
          }, 500)
        } else if (data.status === 'FAILED') {
          ws.close()
          setIsAnalyzing(false)
          setError(data.current_step || '分析失败，请稍后重试')
        }
      })
      wsRef.current = ws

    } catch (err: any) {
      setError(err.message || '提交失败，请检查链接是否正确')
      setIsAnalyzing(false)
    }
  }

  const activeStepIndex = PIPELINE_STEPS.findIndex(s => s.key === status)
  const progressPercent = Math.round(progress * 100)

  return (
    <div className="max-w-2xl mx-auto">
      {/* Hero */}
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold text-gray-900 mb-2">
          <span className="text-4xl mr-2">🛒</span>
          智购助手
        </h1>
        <p className="text-gray-500">
          粘贴淘宝 / 拼多多 / 京东商品链接，AI 帮你判断值不值得买
        </p>
      </div>

      {/* Input */}
      {!isAnalyzing && (
        <div className="card animate-fade-in">
          <div className="flex gap-3">
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSubmit()}
              placeholder="粘贴商品链接，如：https://item.taobao.com/..."
              className="input-field flex-1"
              disabled={isAnalyzing}
            />
            <button
              onClick={handleSubmit}
              disabled={!url.trim() || isAnalyzing}
              className="btn-primary whitespace-nowrap"
            >
              🔍 开始分析
            </button>
          </div>

          {/* Example URLs for dev/testing */}
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="text-xs text-gray-400">试试：</span>
            {['https://mock.shop/item/001', 'https://item.taobao.com/item.htm?id=123456'].map(u => (
              <button
                key={u}
                onClick={() => setUrl(u)}
                className="text-xs text-brand-600 hover:text-brand-700 bg-brand-50 px-2 py-1 rounded"
              >
                {u.includes('mock') ? 'Mock 测试' : '淘宝示例'}
              </button>
            ))}
          </div>

          {error && (
            <div className="mt-4 p-3 bg-red-50 text-red-700 rounded-lg text-sm">{error}</div>
          )}
        </div>
      )}

      {/* Progress */}
      {isAnalyzing && (
        <div className="card animate-fade-in">
          <div className="text-center mb-6">
            <div className="text-4xl mb-2 animate-bounce">
              {PIPELINE_STEPS[activeStepIndex]?.emoji || '🔍'}
            </div>
            <h3 className="text-lg font-semibold">
              {PIPELINE_STEPS[activeStepIndex]?.label || '正在分析...'}
            </h3>
            <p className="text-sm text-gray-400 mt-1">{currentStep}</p>
          </div>

          {/* Progress bar */}
          <div className="w-full bg-gray-100 rounded-full h-3 mb-6">
            <div
              className="bg-gradient-to-r from-brand-500 to-brand-600 h-3 rounded-full transition-all duration-500"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
          <p className="text-center text-sm text-gray-400">{progressPercent}%</p>

          {/* Step indicators */}
          <div className="mt-6 grid grid-cols-3 gap-3">
            {PIPELINE_STEPS.map((step, i) => {
              const isDone = i < activeStepIndex
              const isActive = i === activeStepIndex
              return (
                <div
                  key={step.key}
                  className={`text-center p-2 rounded-lg text-xs transition-colors ${
                    isActive ? 'bg-brand-50 text-brand-700 font-semibold' :
                    isDone ? 'text-green-600' : 'text-gray-300'
                  }`}
                >
                  <div className="text-lg">{step.emoji}</div>
                  <div>{step.label}</div>
                  {isDone && <div className="text-green-500">✓</div>}
                  {isActive && <div className="animate-pulse">⏳</div>}
                </div>
              )
            })}
          </div>

          <p className="text-center text-xs text-gray-400 mt-6">
            分析过程约需 10-30 秒，请耐心等待...
          </p>
        </div>
      )}

      {/* Supported platforms */}
      {!isAnalyzing && (
        <div className="mt-8 text-center">
          <p className="text-sm text-gray-400 mb-3">支持平台</p>
          <div className="flex justify-center gap-4">
            {[
              { name: '淘宝', icon: '🟠', color: 'bg-orange-50 text-orange-700' },
              { name: '拼多多', icon: '🔴', color: 'bg-red-50 text-red-700' },
              { name: '京东', icon: '🔵', color: 'bg-blue-50 text-blue-700' },
              { name: '抖音电商', icon: '⚫', color: 'bg-gray-100 text-gray-700' },
            ].map(p => (
              <div key={p.name} className={`px-4 py-2 rounded-xl text-sm font-medium ${p.color}`}>
                {p.icon} {p.name}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
