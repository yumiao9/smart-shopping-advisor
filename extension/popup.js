/**
 * 智购助手 - 弹窗脚本
 * 展示商品信息 + 分析结果
 */

let API_BASE = 'http://localhost:8000/api/v1';
const USER_ID = 'browser-extension-user';

// Load settings before anything else
async function loadSettings() {
  return new Promise((resolve) => {
    chrome.storage.local.get(['apiBase', 'userProfile', 'lastAnalysis'], (result) => {
      if (result.apiBase) API_BASE = result.apiBase;
      resolve(result);
    });
  });
}

// ── State ───────────────────────────────────────────────
let currentProduct = null;
let analysisResult = null;
let isAnalyzing = false;

// ── Init ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
  // Load settings first
  const settings = await loadSettings();
  if (settings.lastAnalysis) analysisResult = settings.lastAnalysis;
  if (settings.userProfile) userProfile = settings.userProfile;

  // Try to get product from content script
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    // Try to get stored data from content script
    const response = await chrome.tabs.sendMessage(tab.id, { action: 'get_product' });
    if (response && response.data) {
      currentProduct = response.data;
    }
  } catch (e) {
    // Content script might not be injected yet, try sessionStorage via executeScript
    try {
      const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
      const results = await chrome.scripting.executeScript({
        target: { tabId: tab.id },
        func: () => {
          try {
            return sessionStorage.getItem('__smart_shopping_data__');
          } catch(e) { return null; }
        }
      });
      if (results && results[0] && results[0].result) {
        currentProduct = JSON.parse(results[0].result);
      }
    } catch(e) {}
  }

  // Load last analysis from storage
  try {
    const stored = await chrome.storage.local.get('lastAnalysis');
    if (stored.lastAnalysis) {
      analysisResult = stored.lastAnalysis;
    }
  } catch(e) {}

  render();
});

// ── Render ──────────────────────────────────────────────
function render() {
  const app = document.getElementById('app');

  if (analysisResult) {
    app.innerHTML = renderResult();
    return;
  }

  if (currentProduct) {
    app.innerHTML = renderProductCard();
    bindEvents();
    return;
  }

  app.innerHTML = `
    <div class="no-product">
      <div class="icon">🛍️</div>
      <p>打开淘宝/拼多多/京东商品页面</p>
      <p style="font-size:11px;margin-top:4px;">插件会自动识别商品信息</p>
    </div>
  `;
}

function renderProductCard() {
  const p = currentProduct;
  const priceStr = p.price ? `<div class="price">¥${p.price.toFixed(2)}</div>` : '';
  const reviewCount = p.reviews ? `<span>${p.reviews.length} 条评论</span>` : '';

  return `
    <div class="product-card">
      ${p.main_image ? `<img src="${p.main_image}" alt="">` : '<img src="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><rect fill=%22%23e2e8f0%22 width=%22100%22 height=%22100%22/></svg>">'}
      <div class="info">
        <div class="title">${escapeHtml(p.title)}</div>
        <div class="meta">
          <span class="badge">${escapeHtml(p.platform || '')}</span>
          ${p.seller_name ? `<span>${escapeHtml(p.seller_name)}</span>` : ''}
          ${reviewCount}
        </div>
        ${priceStr}
      </div>
    </div>
    <button class="btn btn-analyze" id="btn-analyze" ${isAnalyzing ? 'disabled' : ''}>
      ${isAnalyzing ? '分析中...' : '🔍 开始 AI 分析'}
    </button>
    ${isAnalyzing ? '<div class="loading" id="loading"><div class="spinner"></div><p style="margin-top:8px;color:#64748b;">正在分析评论、比价、尺码...</p></div>' : ''}
  `;
}

function renderResult() {
  const r = analysisResult;
  const vc = {
    BUY: { emoji: '✅', label: '推荐购买', bg: '#ecfdf5', color: '#059669' },
    CONSIDER: { emoji: '🤔', label: '可以考虑', bg: '#fffbeb', color: '#d97706' },
    SKIP: { emoji: '❌', label: '不推荐', bg: '#fef2f2', color: '#dc2626' },
  };
  const v = vc[r.verdict] || vc.CONSIDER;
  const scores = r.scores || {};

  const scoreItems = [
    { key: 'review_quality', label: '评论', icon: '💬' },
    { key: 'price_value', label: '价格', icon: '💰' },
    { key: 'size_match', label: '尺码', icon: '📏' },
    { key: 'seller_trust', label: '店铺', icon: '🏪' },
    { key: 'aesthetic_match', label: '风格', icon: '✨' },
  ];

  let html = '<div class="result">';

  // Verdict
  html += `<div class="verdict" style="background:${v.bg}">
    <div class="emoji">${v.emoji}</div>
    <div class="label" style="color:${v.color}">${v.label}</div>
    <div class="score">${r.overall_score || '?'}<span style="font-size:14px;opacity:0.5">/100</span></div>
    ${r.summary ? `<div style="font-size:12px;margin-top:4px;color:#64748b">${escapeHtml(r.summary)}</div>` : ''}
  </div>`;

  // Scores
  html += '<div class="scores">';
  scoreItems.forEach(s => {
    const val = scores[s.key] || 0;
    const color = val >= 70 ? '#059669' : val >= 50 ? '#d97706' : '#dc2626';
    html += `<div class="score-item"><div style="font-size:12px">${s.icon}</div><div class="val" style="color:${color}">${val}</div><div class="lbl">${s.label}</div></div>`;
  });
  html += '</div>';

  // Reasoning
  if (r.reasoning) {
    html += `<div class="section"><h3>🤖 AI 分析</h3><p>${escapeHtml(r.reasoning)}</p></div>`;
  }

  // Risks
  if (r.risks && r.risks.length > 0) {
    html += '<div class="risks"><strong>⚠️ 风险提示</strong><ul>';
    r.risks.forEach(risk => { html += `<li>${escapeHtml(risk)}</li>`; });
    html += '</ul></div>';
  }

  // Price detail
  if (r.price_analysis) {
    const pa = r.price_analysis;
    html += `<div class="section"><h3>💰 价格</h3><p>${escapeHtml(pa.assessment || '')}`;
    if (pa.current_price) html += ` | 当前 ¥${pa.current_price}`;
    if (pa.discount_rate) html += ` | 折扣 ${pa.discount_rate}%`;
    html += '</p></div>';
  }

  // Size
  if (r.size_recommendation) {
    const sr = r.size_recommendation;
    html += `<div class="section"><h3>📏 尺码</h3><p>${escapeHtml(sr.reasoning || '')}`;
    if (sr.recommended_size) html += ` <strong>推荐: ${escapeHtml(sr.recommended_size)}</strong>`;
    html += '</p></div>';
  }

  // Actions
  html += `<button class="btn btn-analyze" id="btn-reanalyze" style="margin-top:8px;">🔄 重新分析</button>`;
  html += '</div>';

  // Product card (mini)
  if (currentProduct) {
    html = `<div class="product-card">
      ${currentProduct.main_image ? `<img src="${currentProduct.main_image}">` : ''}
      <div class="info">
        <div class="title">${escapeHtml(currentProduct.title)}</div>
        <div class="price">¥${(currentProduct.price || 0).toFixed(2)}</div>
      </div>
    </div>` + html;
  }

  return html;
}

// ── Events ──────────────────────────────────────────────
function bindEvents() {
  const btn = document.getElementById('btn-analyze');
  if (btn) {
    btn.addEventListener('click', startAnalysis);
  }

  const reBtn = document.getElementById('btn-reanalyze');
  if (reBtn) {
    reBtn.addEventListener('click', () => {
      analysisResult = null;
      chrome.storage.local.remove('lastAnalysis');
      render();
    });
  }
}

async function startAnalysis() {
  if (!currentProduct || isAnalyzing) return;
  isAnalyzing = true;
  render();

  // Get user profile from storage
  let userProfile = null;
  try {
    const stored = await chrome.storage.local.get('userProfile');
    if (stored.userProfile) userProfile = stored.userProfile;
  } catch(e) {}

  try {
    const res = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        product_url: currentProduct.url || location.href,
        user_id: USER_ID,
        user_profile: userProfile,
        // Pass pre-extracted data to skip scraping step
        extracted_data: {
          title: currentProduct.title,
          price: currentProduct.price,
          original_price: currentProduct.original_price,
          main_image_url: currentProduct.main_image,
          platform: currentProduct.platform,
          category: currentProduct.category,
          seller_name: currentProduct.seller_name,
          reviews: currentProduct.reviews || [],
        }
      }),
    });

    if (!res.ok) throw new Error('API error');

    const { task_id } = await res.json();

    // Poll for result
    await pollResult(task_id);

  } catch(err) {
    alert('分析失败: ' + err.message);
    isAnalyzing = false;
    render();
  }
}

async function pollResult(taskId) {
  const maxAttempts = 30;
  for (let i = 0; i < maxAttempts; i++) {
    await sleep(1500);

    try {
      const res = await fetch(`${API_BASE}/analyze/${taskId}/result`);
      if (res.status === 400) continue; // Not ready yet

      if (res.ok) {
        analysisResult = await res.json();
        isAnalyzing = false;

        // Save to storage
        await chrome.storage.local.set({ lastAnalysis: analysisResult });
        render();
        return;
      }

      // Check status
      const statusRes = await fetch(`${API_BASE}/analyze/${taskId}`);
      if (statusRes.ok) {
        const status = await statusRes.json();
        const app = document.getElementById('app');
        const loadingEl = document.getElementById('loading');
        if (loadingEl && status.current_step) {
          loadingEl.innerHTML = `<div class="spinner"></div><p style="margin-top:8px;color:#64748b">${escapeHtml(status.current_step)}</p>`;
        }
        if (status.status === 'FAILED') {
          throw new Error(status.error_message || '分析失败');
        }
      }
    } catch(err) {
      if (err.message !== 'Failed to fetch') throw err;
    }
  }

  throw new Error('分析超时，请稍后重试');
}

// ── Helpers ─────────────────────────────────────────────
function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

function sleep(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
