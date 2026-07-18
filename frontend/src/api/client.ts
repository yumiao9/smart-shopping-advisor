/** API client for Smart Shopping Advisor */

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const WS_BASE = import.meta.env.VITE_WS_URL || 'ws://localhost:8000'

// ── Analysis ──────────────────────────────────────────

export interface AnalyzeRequest {
  product_url: string
  user_id?: string
  user_profile?: UserProfileInput
}

export interface TaskStatus {
  task_id: string
  status: string
  progress: number
  current_step: string | null
  product_url: string
  platform: string | null
  error_message: string | null
  created_at: string
  completed_at: string | null
}

export interface AnalysisResult {
  task_id: string
  status: string
  product_title?: string
  product_url?: string
  platform?: string
  verdict?: 'BUY' | 'CONSIDER' | 'SKIP'
  overall_score?: number
  scores?: {
    review_quality: number
    price_value: number
    size_match: number
    seller_trust: number
    aesthetic_match: number
  }
  summary?: string
  reasoning?: string
  risks: string[]
  review_analysis?: ReviewAnalysis
  price_analysis?: PriceAnalysis
  size_recommendation?: SizeRecommendation
  created_at?: string
  completed_at?: string
}

export interface ReviewAnalysis {
  overall_score: number
  total_reviews: number
  fake_count: number
  fake_ratio: number
  genuine_ratio: number
  weighted_avg_rating: number
  raw_avg_rating: number
  pros: string[]
  cons: string[]
}

export interface PriceAnalysis {
  price_score: number
  is_good_deal: boolean
  current_price: number | null
  original_price: number | null
  discount_rate: number | null
  assessment: string
  cross_platform: Array<{ platform: string; price: number }>
}

export interface SizeRecommendation {
  recommended_size: string | null
  confidence: number
  reasoning: string
  sizing_bias: string | null
  method: string
  warnings: string[]
}

// ── User ──────────────────────────────────────────────

export interface UserProfileInput {
  gender?: 'male' | 'female' | 'other'
  height_cm?: number
  weight_kg?: number
  bust_cm?: number
  waist_cm?: number
  hip_cm?: number
  shoulder_cm?: number
  shoe_size?: number
  ring_size?: number
  wrist_cm?: number
  neck_cm?: number
  fit_preference?: 'loose' | 'tight' | 'regular'
  style_tags?: string[]
  budget_range_min?: number
  budget_range_max?: number
  metal_allergy?: boolean
  avoid_materials?: string[]
}

export interface UserProfile extends UserProfileInput {
  id: string
  user_id: string
}

// ── API calls ─────────────────────────────────────────

export async function startAnalysis(data: AnalyzeRequest): Promise<{ task_id: string; status: string }> {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok) throw new Error((await res.json()).detail || 'Failed to start analysis')
  return res.json()
}

export async function getTaskStatus(taskId: string): Promise<TaskStatus> {
  const res = await fetch(`${API_BASE}/analyze/${taskId}`)
  if (!res.ok) throw new Error('Task not found')
  return res.json()
}

export async function getTaskResult(taskId: string): Promise<AnalysisResult> {
  const res = await fetch(`${API_BASE}/analyze/${taskId}/result`)
  if (!res.ok) throw new Error('Result not available')
  return res.json()
}

export async function getUserProfile(userId: string): Promise<UserProfile> {
  const res = await fetch(`${API_BASE}/user/profile?user_id=${userId}`)
  if (!res.ok) throw new Error('Profile not found')
  return res.json()
}

export async function saveUserProfile(userId: string, profile: UserProfileInput): Promise<UserProfile> {
  const res = await fetch(`${API_BASE}/user/profile?user_id=${userId}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(profile),
  })
  if (!res.ok) throw new Error('Failed to save profile')
  return res.json()
}

export async function getHistory(userId?: string, limit = 20): Promise<any> {
  const params = new URLSearchParams({ limit: String(limit) })
  if (userId) params.set('user_id', userId)
  const res = await fetch(`${API_BASE}/history?${params}`)
  if (!res.ok) throw new Error('Failed to fetch history')
  return res.json()
}

// ── WebSocket ─────────────────────────────────────────

export function createProgressSocket(taskId: string, onMessage: (data: any) => void): WebSocket {
  const ws = new WebSocket(`${WS_BASE}/ws/analyze/${taskId}`)
  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      onMessage(data)
    } catch { /* ignore */ }
  }
  ws.onerror = () => { /* silent */ }
  return ws
}
