"""Abstract base class for all e-commerce platform adapters."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ProductInfo:
    """Unified product data structure across platforms."""
    platform: str
    platform_product_id: str
    url: str
    title: str
    price: Optional[float] = None
    original_price: Optional[float] = None
    main_image_url: Optional[str] = None
    images: list[str] = field(default_factory=list)
    category: Optional[str] = None
    sub_category: Optional[str] = None
    product_type: str = "clothing"
    specs: dict = field(default_factory=dict)
    size_chart: dict = field(default_factory=dict)
    material: Optional[str] = None
    brand: Optional[str] = None
    sales_count: Optional[int] = None
    monthly_sales: Optional[int] = None


@dataclass
class ReviewInfo:
    """Unified review data structure."""
    rating: int  # 1-5
    content: str
    images: list[str] = field(default_factory=list)
    is_follow_up: bool = False
    follow_up_content: Optional[str] = None
    follow_up_days: Optional[int] = None
    reviewer_name: str = ""
    reviewer_level: Optional[str] = None
    is_anonymous: bool = False
    review_date: Optional[datetime] = None
    helpful_count: int = 0
    sku_info: Optional[str] = None


@dataclass
class SellerInfo:
    """Unified seller data structure."""
    platform: str
    platform_seller_id: str
    name: str
    rating: Optional[float] = None
    description_match: Optional[float] = None
    service_rating: Optional[float] = None
    shipping_rating: Optional[float] = None
    store_age_days: Optional[int] = None


class PlatformAdapter(ABC):
    """Abstract base for e-commerce platform adapters.

    Strategy: API first, browser fallback.
    Each platform implements extract_via_api() and extract_via_browser().
    The base extract() method handles the fallback logic.
    """

    platform_name: str = ""
    domain_patterns: list[str] = []

    def can_handle(self, url: str) -> bool:
        """Check if this adapter can handle the given URL."""
        return any(domain in url for domain in self.domain_patterns)

    # ── API methods (preferred) ──────────────────────────────

    @abstractmethod
    async def extract_via_api(self, url: str) -> Optional[ProductInfo]:
        """Try to extract product info via official API. Returns None if unavailable."""
        ...

    @abstractmethod
    async def extract_reviews_via_api(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        """Try to extract reviews via official API."""
        ...

    # ── Browser methods (fallback) ───────────────────────────

    @abstractmethod
    async def extract_via_browser(self, url: str) -> ProductInfo:
        """Extract product info via browser automation."""
        ...

    @abstractmethod
    async def extract_reviews_via_browser(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        """Extract reviews via browser automation."""
        ...

    # ── Seller ───────────────────────────────────────────────

    @abstractmethod
    async def extract_seller_info(self, url: str) -> Optional[SellerInfo]:
        """Extract seller/store information."""
        ...

    # ── Unified entry points ─────────────────────────────────

    async def extract_product_info(self, url: str) -> ProductInfo:
        """Unified entry: API first, browser fallback."""
        result = await self.extract_via_api(url)
        if result and result.title and result.price:
            return result
        return await self.extract_via_browser(url)

    async def extract_reviews(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        """Unified entry: API first, browser fallback."""
        reviews = await self.extract_reviews_via_api(url, max_pages)
        if reviews:
            return reviews
        return await self.extract_reviews_via_browser(url, max_pages)
