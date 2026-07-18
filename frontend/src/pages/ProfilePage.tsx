import { useState } from 'react'
import { UserProfileInput, saveUserProfile } from '../api/client'

const USER_ID = 'default-user'  // Simplified: single user for MVP

const MEASUREMENT_FIELDS = [
  { key: 'height_cm', label: '身高 (cm)', icon: '📏', placeholder: '如：165' },
  { key: 'weight_kg', label: '体重 (kg)', icon: '⚖️', placeholder: '如：55' },
  { key: 'bust_cm', label: '胸围 (cm)', icon: '📐', placeholder: '如：86' },
  { key: 'waist_cm', label: '腰围 (cm)', icon: '📐', placeholder: '如：68' },
  { key: 'hip_cm', label: '臀围 (cm)', icon: '📐', placeholder: '如：92' },
  { key: 'shoulder_cm', label: '肩宽 (cm)', icon: '📐', placeholder: '如：38' },
  { key: 'shoe_size', label: '鞋码', icon: '👟', placeholder: '如：38' },
  { key: 'ring_size', label: '戒指圈号', icon: '💍', placeholder: '如：12' },
  { key: 'wrist_cm', label: '手腕围 (cm)', icon: '⌚', placeholder: '如：15' },
  { key: 'neck_cm', label: '颈围 (cm)', icon: '📿', placeholder: '如：33' },
]

export default function ProfilePage() {
  const [profile, setProfile] = useState<UserProfileInput>({
    gender: 'female',
    fit_preference: 'regular',
    style_tags: [],
    metal_allergy: false,
    avoid_materials: [],
  })
  const [saved, setSaved] = useState(false)

  const updateField = (key: string, value: any) => {
    setProfile(prev => ({ ...prev, [key]: value }))
    setSaved(false)
  }

  const handleSave = async () => {
    try {
      await saveUserProfile(USER_ID, profile)
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch (err) {
      alert('保存失败，请稍后重试')
    }
  }

  return (
    <div className="max-w-2xl mx-auto animate-fade-in">
      <h1 className="text-2xl font-bold text-gray-900 mb-2">👤 我的购物画像</h1>
      <p className="text-gray-500 mb-6">
        填写越详细，AI 的尺码推荐和购买建议越准确
      </p>

      <div className="space-y-6">
        {/* Basic Info */}
        <div className="card">
          <h3 className="font-semibold text-gray-700 mb-4">基本信息</h3>
          <div className="flex gap-4">
            <select
              value={profile.gender || 'female'}
              onChange={e => updateField('gender', e.target.value)}
              className="input-field"
            >
              <option value="female">女性</option>
              <option value="male">男性</option>
              <option value="other">其他</option>
            </select>
            <select
              value={profile.fit_preference || 'regular'}
              onChange={e => updateField('fit_preference', e.target.value)}
              className="input-field"
            >
              <option value="regular">正常版型</option>
              <option value="loose">宽松版型</option>
              <option value="tight">修身版型</option>
            </select>
          </div>
        </div>

        {/* Body Measurements */}
        <div className="card">
          <h3 className="font-semibold text-gray-700 mb-4">身体数据</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
            {MEASUREMENT_FIELDS.map(field => (
              <div key={field.key}>
                <label className="block text-sm text-gray-500 mb-1">
                  {field.icon} {field.label}
                </label>
                <input
                  type="number"
                  step="0.1"
                  placeholder={field.placeholder}
                  value={(profile as any)[field.key] || ''}
                  onChange={e => updateField(field.key, e.target.value ? parseFloat(e.target.value) : undefined)}
                  className="input-field"
                />
              </div>
            ))}
          </div>
        </div>

        {/* Preferences */}
        <div className="card">
          <h3 className="font-semibold text-gray-700 mb-4">偏好设置</h3>

          {/* Style tags */}
          <div className="mb-4">
            <label className="block text-sm text-gray-500 mb-2">风格偏好</label>
            <div className="flex flex-wrap gap-2">
              {['简约', '韩系', '日系', '欧美', '街头', '通勤', '甜美', '复古', '运动', '文艺'].map(tag => (
                <button
                  key={tag}
                  onClick={() => {
                    const tags = profile.style_tags || []
                    const newTags = tags.includes(tag)
                      ? tags.filter(t => t !== tag)
                      : [...tags, tag]
                    updateField('style_tags', newTags)
                  }}
                  className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                    (profile.style_tags || []).includes(tag)
                      ? 'bg-brand-600 text-white'
                      : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                  }`}
                >
                  {tag}
                </button>
              ))}
            </div>
          </div>

          {/* Budget */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-sm text-gray-500 mb-1">最低预算 (元)</label>
              <input
                type="number" placeholder="如：50"
                value={profile.budget_range_min || ''}
                onChange={e => updateField('budget_range_min', e.target.value ? parseFloat(e.target.value) : undefined)}
                className="input-field"
              />
            </div>
            <div>
              <label className="block text-sm text-gray-500 mb-1">最高预算 (元)</label>
              <input
                type="number" placeholder="如：500"
                value={profile.budget_range_max || ''}
                onChange={e => updateField('budget_range_max', e.target.value ? parseFloat(e.target.value) : undefined)}
                className="input-field"
              />
            </div>
          </div>

          {/* Metal allergy */}
          <div className="flex items-center gap-3">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={profile.metal_allergy || false}
                onChange={e => updateField('metal_allergy', e.target.checked)}
                className="w-4 h-4 text-brand-600 rounded"
              />
              <span className="text-sm text-gray-500">我有金属过敏</span>
            </label>
            {profile.metal_allergy && (
              <div className="flex-1">
                <input
                  type="text"
                  placeholder="避开材质（逗号分隔），如：合金,铜"
                  value={(profile.avoid_materials || []).join(',')}
                  onChange={e => updateField('avoid_materials', e.target.value.split(',').map(s => s.trim()).filter(Boolean))}
                  className="input-field text-sm"
                />
              </div>
            )}
          </div>
        </div>

        {/* Save */}
        <div className="flex justify-center gap-3">
          <button onClick={handleSave} className="btn-primary text-lg px-8">
            💾 {saved ? '已保存 ✓' : '保存画像'}
          </button>
        </div>

        {saved && (
          <div className="text-center text-green-600 text-sm animate-fade-in">
            画像保存成功！现在可以开始分析商品了
          </div>
        )}
      </div>
    </div>
  )
}
