"""Taobao/Tmall platform adapter — real browser-based scraping.

Requirements:
- Playwright + Chromium installed
- For best results: log into Taobao first (see USAGE note below)

USAGE:
  The adapter uses a persistent browser profile. On first run:
  1. Set PLAYWRIGHT_HEADLESS=false in .env
  2. The browser will open visibly
  3. Manually log into Taobao when prompted
  4. Cookies are saved for subsequent runs
  5. Switch back to headless mode after login
"""

import asyncio
import os
import random
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse, parse_qs

from loguru import logger

from app.adapters.base import PlatformAdapter, ProductInfo, ReviewInfo, SellerInfo
from app.config import get_settings

settings = get_settings()

# Persistent browser data directory for cookies/login persistence
USER_DATA_DIR = Path(__file__).parent.parent.parent / "browser_data" / "taobao"

try:
    from playwright.async_api import async_playwright, Page, BrowserContext
    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False
    async_playwright = None
    Page = None
    logger.warning("Playwright not installed. Install with: pip install playwright && playwright install chromium")


class TaobaoAdapter(PlatformAdapter):
    """Taobao/Tmall adapter using Playwright browser automation.

    Features:
    - Persistent browser profile (saves login cookies)
    - Human-like delays and behavior
    - Multi-layer fallback for product info extraction
    - Review extraction from mobile API endpoint (less protected)
    """

    platform_name = "taobao"
    domain_patterns = [
        "taobao.com", "tmall.com", "detail.tmall.com",
        "item.taobao.com", "m.tb.cn", "h5.m.taobao.com",
    ]

    # Use mobile user agent — mobile pages are often simpler and less protected
    MOBILE_UA = (
        "Mozilla/5.0 (Linux; Android 13; Pixel 7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Mobile Safari/537.36"
    )

    def __init__(self):
        self._playwright = None
        self._browser = None
        self._context: Optional[BrowserContext] = None

    async def _ensure_browser(self):
        """Initialize browser with persistent context for cookie storage."""
        if self._context is not None:
            return

        if not HAS_PLAYWRIGHT:
            raise RuntimeError("Playwright not installed. Run: pip install playwright && playwright install chromium")

        USER_DATA_DIR.mkdir(parents=True, exist_ok=True)

        self._playwright = await async_playwright().start()

        # Use system Edge browser - non-persistent for stability
        self._browser = await self._playwright.chromium.launch(
            headless=settings.PLAYWRIGHT_HEADLESS,
            channel="msedge",
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"],
        )
        self._context = await self._browser.new_context(
            viewport={"width": 412, "height": 915},
            user_agent=self.MOBILE_UA,
            locale="zh-CN",
        )

        # Inject stealth scripts on every page
        await self._context.add_init_script("""
            // Override navigator properties
            Object.defineProperty(navigator, 'webdriver', {get: () => false});
            Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
            Object.defineProperty(navigator, 'languages', {get: () => ['zh-CN', 'zh', 'en']});
            Object.defineProperty(navigator, 'platform', {get: () => 'Linux armv8l'});
            // Override chrome property
            window.chrome = { runtime: {} };
            // Override permissions
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                Promise.resolve({state: Notification.permission}) :
                originalQuery(parameters)
            );
        """)

        logger.info(f"[Taobao] Browser ready (headless={settings.PLAYWRIGHT_HEADLESS})")

    async def _new_page(self) -> Page:
        await self._ensure_browser()
        page = await self._context.new_page()
        return page

    async def _random_delay(self, min_s: float = None, max_s: float = None):
        """Random delay to simulate human reading/scrolling."""
        await asyncio.sleep(random.uniform(
            min_s or settings.REQUEST_DELAY_MIN,
            max_s or settings.REQUEST_DELAY_MAX
        ))

    def _extract_product_id(self, url: str) -> str:
        """Extract product ID from Taobao/Tmall URL."""
        parsed = urlparse(url)

        # Handle short URLs (m.tb.cn)
        if "m.tb.cn" in parsed.netloc:
            return str(hash(url))[:12]

        params = parse_qs(parsed.query)
        if "id" in params:
            return params["id"][0]

        # Tmall item ID format
        match = re.search(r'/item/(\d+)', parsed.path)
        if match:
            return match.group(1)

        # Fallback
        match = re.search(r'/(\d{8,})', parsed.path)
        if match:
            return match.group(1)

        return str(hash(url))[:12]

    # ── API methods ────────────────────────────────────────────

    async def extract_via_api(self, url: str) -> Optional[ProductInfo]:
        """Try Taobao unofficial mobile API endpoint first (less protected)."""
        product_id = self._extract_product_id(url)
        page = None
        try:
            page = await self._new_page()

            # Mobile detail page API — lighter and less protected
            api_url = f"https://h5api.m.taobao.com/h5/mtop.taobao.detail.getdetail/6.0/?data=%7B%22itemNumId%22%3A%22{product_id}%22%7D"
            await page.goto(api_url, wait_until="domcontentloaded", timeout=15000)

            # Try to get JSON response
            content = await page.content()

            if '"data"' in content and '"item"' in content:
                logger.info(f"[Taobao] Mobile API succeeded for {product_id}")
                return await self._parse_mobile_api(content, url, product_id)

        except Exception as e:
            logger.debug(f"[Taobao] Mobile API failed: {e}")
        finally:
            if page:
                await page.close()

        return None  # Fall through to browser method

    async def _parse_mobile_api(self, content: str, url: str, product_id: str) -> Optional[ProductInfo]:
        """Try to parse mobile API response."""
        try:
            import json
            # Extract JSON from the page
            match = re.search(r'"data"\s*:\s*({.+})', content, re.DOTALL)
            if not match:
                return None

            data = json.loads(match.group(0).replace('"data":', '', 1))
            item = data.get("item", {})

            title = item.get("title", "")
            if not title:
                return None

            price = None
            price_info = item.get("price", {})
            if isinstance(price_info, dict):
                price = float(price_info.get("priceMoney", 0)) / 100

            return ProductInfo(
                platform="taobao",
                platform_product_id=product_id,
                url=url,
                title=title,
                price=price,
                main_image_url=item.get("images", [None])[0] if item.get("images") else None,
                category=item.get("rootCategoryId", ""),
                product_type=self._guess_product_type(title, ""),
            )
        except Exception:
            return None

    # ── Browser methods ─────────────────────────────────────────

    async def extract_via_browser(self, url: str) -> ProductInfo:
        """Extract product info via full browser rendering."""
        logger.info(f"[Taobao] Browser extraction: {url}")
        page = await self._new_page()
        product_id = self._extract_product_id(url)

        # Capture API responses for product data
        api_data = {}

        async def handle_response(response):
            if "detail" in response.url.lower() or "getitem" in response.url.lower():
                try:
                    body = await response.text()
                    if body and len(body) > 100 and "title" in body.lower():
                        api_data["response"] = body
                except Exception:
                    pass

        page.on("response", handle_response)

        try:
            # Go directly to desktop URL
            desktop_url = f"https://item.taobao.com/item.htm?id={product_id}"
            await page.goto(desktop_url, wait_until="networkidle", timeout=40000)
            await page.wait_for_timeout(3000)

            page_title = await page.title()
            page_url = page.url
            logger.info(f"[Taobao] Loaded: '{page_title[:60]}' @ {page_url[:80]}")

            title = ""
            price = None
            original_price = None
            main_image = ""

            # First: try to extract from API response
            if api_data.get("response"):
                import json as _json
                try:
                    raw = api_data["response"]
                    # Try to find JSON in the response
                    for match in re.finditer(r'\{[^}]+"title"[^}]+\}', raw):
                        try:
                            item = _json.loads(match.group())
                            if item.get("title"):
                                title = item.get("title", "")
                                if "price" in item:
                                    price = float(str(item["price"]).replace(",", ""))
                                if "originalPrice" in item:
                                    original_price = float(str(item["originalPrice"]).replace(",", ""))
                                if item.get("pics"):
                                    main_image = item["pics"][0] if isinstance(item["pics"], list) else str(item["pics"])
                                break
                        except _json.JSONDecodeError:
                            continue
                    logger.info(f"[Taobao] API extraction: title={bool(title)}, price={price}")
                except Exception:
                    pass

            # Second: try DOM selectors
            if not title:
                body_text = await page.evaluate("() => document.body ? document.body.innerText.substring(0, 1000) : ''")

                for sel in ["h1", "[data-spm='1000983']", ".tb-main-title", ".ItemTitle"]:
                    title = await self._safe_text(page, sel)
                    if title and len(title) > 5:
                        break

                # Fallback: extract from body text
                if not title or len(title) < 5:
                    lines = [l.strip() for l in body_text.split('\n') if len(l.strip()) > 10]
                    for line in lines:
                        if any(kw in line for kw in ["天猫", "淘宝", "我的", "购物车", "收藏", "店铺", "首页"]):
                            continue
                        if len(line) > 15:
                            title = line[:200]
                            break
                    if not title and lines:
                        title = lines[0][:200]

            if not price:
                for sel in [".tb-rmb-num", ".tm-price", ".price"]:
                    pt = await self._safe_text(page, sel)
                    if pt:
                        price = self._parse_price(pt)
                        if price: break

            logger.info(f"[Taobao] Extracted: title='{(title or '')[:50]}', price={price}")

            return ProductInfo(
                platform="taobao",
                platform_product_id=product_id,
                url=url,
                title=title or "未能获取商品标题",
                price=price,
                original_price=original_price,
                main_image_url=main_image,
                product_type=self._guess_product_type(title, ""),
            )

        except Exception as e:
            logger.error(f"[Taobao] Browser extraction failed: {e}")
            return ProductInfo(
                platform="taobao",
                platform_product_id=product_id,
                url=url,
                title=f"获取失败: {str(e)[:100]}",
            )
        finally:
            await page.close()

    async def extract_reviews_via_browser(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        """Extract reviews — try multiple endpoints."""
        product_id = self._extract_product_id(url)
        reviews: list[ReviewInfo] = []

        # Try mobile review API first (less protected)
        page = await self._new_page()
        try:
            # Mobile rate list API
            for page_num in range(1, min(max_pages + 1, 6)):  # Limit to 5 pages to be safe
                rate_url = (
                    f"https://h5api.m.taobao.com/h5/mtop.taobao.rate.detaillist.get/4.0/"
                    f"?data=%7B%22itemId%22%3A%22{product_id}%22%2C%22pageNo%22%3A{page_num}%2C%22pageSize%22%3A20%7D"
                )
                try:
                    await page.goto(rate_url, wait_until="domcontentloaded", timeout=15000)
                    await self._random_delay(0.5, 1.5)

                    content = await page.content()
                    page_reviews = self._parse_rate_api(content)

                    if not page_reviews:
                        # Try HTML review page
                        break

                    reviews.extend(page_reviews)
                    if len(page_reviews) < 15:
                        break  # Fewer reviews = probably last page

                except Exception:
                    break

        except Exception as e:
            logger.error(f"[Taobao] Review extraction failed: {e}")
        finally:
            await page.close()

        # If API failed, try HTML review page
        if not reviews:
            reviews = await self._extract_reviews_html(url, product_id, max_pages)

        logger.info(f"[Taobao] Extracted {len(reviews)} reviews for {product_id}")
        return reviews

    async def _extract_reviews_html(self, url: str, product_id: str, max_pages: int) -> list[ReviewInfo]:
        """Fallback: extract reviews from HTML review page."""
        reviews: list[ReviewInfo] = []
        page = await self._new_page()

        try:
            review_url = f"https://rate.taobao.com/feedRateList.htm?auctionNumId={product_id}&currentPageNum=1"
            await page.goto(review_url, wait_until="domcontentloaded", timeout=20000)
            await self._random_delay(1, 3)

            for _ in range(min(max_pages, 5)):
                await page.wait_for_timeout(2000)

                items = await page.evaluate("""
                    () => {
                        const items = document.querySelectorAll('.rate-grid tr, .rate-item');
                        return Array.from(items).slice(0, 20).map(el => {
                            const stars = el.querySelectorAll('.rate-star-on, .star-on').length || 5;
                            const content = (el.querySelector('.rate-content, .tm-rate-content')?.textContent || '').trim();
                            const date = (el.querySelector('.rate-date, .tm-rate-date')?.textContent || '').trim();
                            const reviewer = (el.querySelector('.rate-user-name, .user-name')?.textContent || '匿名').trim();
                            const sku = (el.querySelector('.rate-sku-info, .sku-info')?.textContent || '').trim();
                            return { rating: stars, content, date, reviewer, sku };
                        });
                    }
                """)

                for item in items:
                    if item.get("content") and len(item["content"]) > 3:
                        reviews.append(ReviewInfo(
                            rating=min(max(int(item.get("rating", 5) or 5), 1), 5),
                            content=item.get("content", ""),
                            reviewer_name=item.get("reviewer", ""),
                            review_date=self._parse_date(item.get("date", "")),
                            sku_info=item.get("sku"),
                        ))

                if len(items) < 10:
                    break

                # Try next page
                try:
                    next_btn = page.locator(".pg-next, .next, a:has-text('下一页')").first
                    if await next_btn.count() > 0 and await next_btn.is_enabled():
                        await next_btn.click()
                    else:
                        break
                except Exception:
                    break

        except Exception as e:
            logger.error(f"[Taobao] HTML review extraction failed: {e}")
        finally:
            await page.close()

        return reviews

    def _parse_rate_api(self, content: str) -> list[ReviewInfo]:
        """Parse mobile rate API response."""
        reviews = []
        try:
            import json
            match = re.search(r'"rateList"\s*:\s*(\[.+?\])', content, re.DOTALL)
            if not match:
                return reviews

            rate_list = json.loads(match.group(1))
            for r in rate_list:
                reviews.append(ReviewInfo(
                    rating=r.get("rate", 5),
                    content=r.get("rateContent", ""),
                    images=r.get("pics", []) if isinstance(r.get("pics"), list) else [],
                    reviewer_name=r.get("displayUserNick", "匿名"),
                    review_date=datetime.fromtimestamp(r.get("rateDate", 0) / 1000) if r.get("rateDate") else None,
                    sku_info=r.get("auctionSku", ""),
                ))
        except Exception:
            pass
        return reviews

    async def extract_reviews_via_api(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        """API reviews return empty — always use browser for Taobao."""
        return []  # Force browser fallback

    async def extract_seller_info(self, url: str) -> Optional[SellerInfo]:
        """Extract seller info."""
        page = await self._new_page()
        try:
            product_id = self._extract_product_id(url)
            mobile_url = f"https://h5.m.taobao.com/awp/core/detail.htm?id={product_id}"
            await page.goto(mobile_url, wait_until="domcontentloaded", timeout=20000)
            await self._random_delay(1, 2)

            # Try to get shop name
            shop_name = ""
            for sel in [".ShopInfo--shopName--", ".shop-name", ".seller-name"]:
                shop_name = await self._safe_text(page, sel)
                if shop_name:
                    break

            return SellerInfo(
                platform="taobao",
                platform_seller_id=shop_name or "unknown",
                name=shop_name or "未知店铺",
            )
        except Exception:
            return SellerInfo(platform="taobao", platform_seller_id="unknown", name="未知店铺")
        finally:
            await page.close()

    # ── Helpers ────────────────────────────────────────────────

    async def _safe_text(self, page: Page, selector: str, fallback: str = "") -> str:
        """Safely extract text from a selector."""
        try:
            el = page.locator(selector).first
            if await el.count() > 0:
                text = (await el.text_content() or "").strip()
                return text
        except Exception:
            pass
        return fallback

    @staticmethod
    def _parse_price(text: str) -> Optional[float]:
        """Parse price from text like '¥199.00' or '199.00'."""
        if not text:
            return None
        match = re.search(r'[\d,.]+', str(text))
        if match:
            return float(match.group().replace(",", ""))
        return None

    @staticmethod
    def _parse_date(text: str) -> Optional[datetime]:
        """Parse various Chinese date formats."""
        if not text:
            return None
        text = text.strip()
        for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%Y年%m月%d日"]:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        match = re.match(r'(\d{1,2})月(\d{1,2})日', text)
        if match:
            return datetime(datetime.now().year, int(match.group(1)), int(match.group(2)))
        return None

    @staticmethod
    def _guess_product_type(title: str, category: str) -> str:
        """Guess product type from title and category."""
        combined = title + category
        if any(kw in combined for kw in ["戒指", "项链", "手链", "耳环", "手镯", "吊坠", "胸针", "耳钉"]):
            return "accessory"
        if any(kw in combined for kw in ["鞋", "靴", "拖鞋", "运动鞋"]):
            return "shoes"
        if any(kw in combined for kw in ["包", "背包", "钱包", "挎包"]):
            return "bag"
        return "clothing"
