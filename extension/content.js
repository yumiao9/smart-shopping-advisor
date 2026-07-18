/**
 * 智购助手 - 内容脚本
 * 自动注入淘宝/拼多多/京东商品页面，提取商品和评论数据
 */
(function() {
  'use strict';

  // ── Platform Detection ─────────────────────────────────
  function detectPlatform() {
    const host = location.hostname;
    if (host.includes('taobao.com') || host.includes('tmall.com')) return 'taobao';
    if (host.includes('pinduoduo.com')) return 'pinduoduo';
    if (host.includes('jd.com')) return 'jd';
    return 'unknown';
  }

  const PLATFORM = detectPlatform();
  if (PLATFORM === 'unknown') return;

  // ── Data Extraction ────────────────────────────────────

  function extractTaobao() {
    const data = { platform: 'taobao', url: location.href };

    // Title - try multiple selectors
    data.title = getText([
      'h1[data-spm="1000983"]',
      '.tb-main-title',
      '.ItemTitle--mainTitle--',
      '[data-e2e="item-title"]',
      'h1'
    ]) || document.title.replace(' - 淘宝', '').replace('-tmall.com-天猫', '').trim();

    // Price
    const priceText = getText([
      '.tb-rmb-num',
      '.tm-price .tm-count',
      '.Price--price--',
      '[data-spm="1000985"]'
    ]);
    data.price = parseFloat((priceText || '').replace(/[¥￥,]/g, '')) || null;

    // Original price
    const origText = getText(['.tb-original-price', '.Price--originalPrice--']);
    data.original_price = parseFloat((origText || '').replace(/[¥￥,]/g, '')) || null;

    // Main image
    const img = document.querySelector('#J_ImgBooth') || document.querySelector('.tb-pic img');
    data.main_image = img ? (img.src || img.getAttribute('data-src')) : '';

    // Category from breadcrumb
    const crumbs = document.querySelectorAll('#J_BreadCrumb .tb-nav-a, .breadcrumb a');
    data.category = Array.from(crumbs).map(e => e.textContent.trim()).filter(Boolean).pop() || '';

    // Sales
    const salesText = getText(['.tb-sell-counter', '.tm-sell-count']);
    data.sales = parseInt((salesText || '').replace(/[^0-9]/g, '')) || null;

    // Seller
    data.seller_name = getText(['.tb-shop-name', '.slogo-shopname', '.shop-name']);

    // Reviews - try to extract from page
    data.reviews = extractReviewsTaobao();

    return data;
  }

  function extractJD() {
    const data = { platform: 'jd', url: location.href };

    data.title = getText(['.sku-name', '.itemName']) || document.title.replace('【', '').split('】')[1] || document.title;
    const priceText = getText(['.p-price .price', '.summary-price .price']);
    data.price = parseFloat((priceText || '').replace(/[¥￥,]/g, '')) || null;
    const origText = getText(['.p-price del', '.summary-price del']);
    data.original_price = parseFloat((origText || '').replace(/[¥￥,]/g, '')) || null;

    const img = document.querySelector('#spec-img') || document.querySelector('.main-img');
    data.main_image = img ? (img.src || img.getAttribute('data-src')) : '';

    data.seller_name = getText(['.J-hove-wrap .name a', '.shop-name']);
    data.reviews = extractReviewsJD();

    return data;
  }

  function extractPDD() {
    const data = { platform: 'pinduoduo', url: location.href };

    data.title = getText(['.goods-name', '.product-title', 'h1']);
    const priceText = getText(['.goods-price', '.price-text', '.current-price']);
    data.price = parseFloat((priceText || '').replace(/[¥￥,]/g, '')) || null;

    const img = document.querySelector('.goods-img img, .main-image img, .carousel img');
    data.main_image = img ? (img.src || img.getAttribute('data-src')) : '';

    data.seller_name = getText(['.mall-name', '.shop-name']);
    data.reviews = extractReviewsPDD();

    return data;
  }

  // ── Review Extraction ──────────────────────────────────

  function extractReviewsTaobao() {
    const reviews = [];
    // Try to find review data in the page
    // Taobao often loads reviews dynamically, check for rate items
    const items = document.querySelectorAll('.rate-grid tr, .tm-rate-item, .rate-item');
    items.forEach((el, i) => {
      if (i >= 50) return;
      const stars = el.querySelectorAll('.rate-star-on, .star-on, .icon-star-selected').length || 0;
      const content = el.querySelector('.rate-content, .tm-rate-content')?.textContent?.trim() || '';
      const date = el.querySelector('.rate-date, .tm-rate-date')?.textContent?.trim() || '';
      const sku = el.querySelector('.rate-sku-info')?.textContent?.trim() || '';
      if (content.length > 3) {
        reviews.push({ rating: Math.max(stars, 1), content, date, sku });
      }
    });
    return reviews;
  }

  function extractReviewsJD() {
    const reviews = [];
    const items = document.querySelectorAll('.comment-item, .J-comment-item');
    items.forEach((el, i) => {
      if (i >= 50) return;
      const stars = el.querySelectorAll('.star-on, .icon-star').length || 5;
      const content = el.querySelector('.comment-con')?.textContent?.trim() || '';
      if (content.length > 3) {
        reviews.push({ rating: Math.max(stars, 1), content });
      }
    });
    return reviews;
  }

  function extractReviewsPDD() {
    const reviews = [];
    const items = document.querySelectorAll('.comment-item, .review-item');
    items.forEach((el, i) => {
      if (i >= 50) return;
      const content = el.querySelector('.comment-content, .review-content')?.textContent?.trim() || '';
      if (content.length > 3) {
        reviews.push({ rating: 5, content });
      }
    });
    return reviews;
  }

  // ── Helper ─────────────────────────────────────────────

  function getText(selectors) {
    for (const sel of selectors) {
      try {
        const el = document.querySelector(sel);
        if (el) return el.textContent.trim();
      } catch(e) {}
    }
    return '';
  }

  // ── Extract & Send ─────────────────────────────────────

  let productData = null;

  if (PLATFORM === 'taobao') productData = extractTaobao();
  else if (PLATFORM === 'jd') productData = extractJD();
  else if (PLATFORM === 'pinduoduo') productData = extractPDD();

  if (productData && productData.title) {
    // Store product data so popup can access it
    chrome.runtime.sendMessage({
      action: 'product_extracted',
      data: productData,
    }).catch(() => {});

    // Also store in sessionStorage for popup
    try {
      sessionStorage.setItem('__smart_shopping_data__', JSON.stringify(productData));
    } catch(e) {}
  }

  // Mark page as product page
  if (productData && productData.title) {
    document.documentElement.setAttribute('data-smart-shopping', 'product');
  }
})();
