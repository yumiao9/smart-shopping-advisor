/**
 * 智购助手 - 后台服务
 * 处理来自 content script 的消息，管理用户画像数据
 */

// Listen for extracted product data from content scripts
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.action === 'product_extracted') {
    // Store extracted data temporarily
    chrome.storage.local.set({
      currentProduct: message.data,
      lastExtracted: Date.now()
    });
  }

  if (message.action === 'get_product') {
    chrome.storage.local.get('currentProduct', (result) => {
      sendResponse({ data: result.currentProduct });
    });
    return true; // Keep message channel open for async response
  }
});

// Initialize storage on install
chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.get('userProfile', (result) => {
    if (!result.userProfile) {
      // Set default empty profile
      chrome.storage.local.set({
        userProfile: {
          gender: 'female',
          fit_preference: 'regular',
          style_tags: [],
        }
      });
    }
  });
});
