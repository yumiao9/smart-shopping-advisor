"""Mock adapter for development and testing.

Returns realistic fake data without needing actual browser/API access.
Used for: unit tests, frontend development, CI pipelines.
"""

import uuid
import random
from datetime import datetime, timedelta
from typing import Optional

from app.adapters.base import PlatformAdapter, ProductInfo, ReviewInfo, SellerInfo

# Sample data pools for realistic mock generation
SAMPLE_PRODUCTS = [
    {
        "title": "韩版宽松显瘦高腰阔腿裤女春季新款垂感直筒裤",
        "category": "女装",
        "sub_category": "裤子",
        "price": 129.00,
        "original_price": 259.00,
        "product_type": "clothing",
        "material": "涤纶混纺",
        "brand": "韩都衣舍",
        "sales_count": 15420,
        "monthly_sales": 2340,
    },
    {
        "title": "S925纯银小蛮腰项链女锁骨链轻奢小众设计感",
        "category": "饰品",
        "sub_category": "项链",
        "price": 89.00,
        "original_price": 199.00,
        "product_type": "accessory",
        "material": "925银",
        "brand": "周小福",
        "sales_count": 8900,
        "monthly_sales": 1200,
    },
    {
        "title": "男士纯棉简约圆领短袖T恤夏季新款透气打底衫",
        "category": "男装",
        "sub_category": "T恤",
        "price": 59.90,
        "original_price": 119.00,
        "product_type": "clothing",
        "material": "100%纯棉",
        "brand": "海澜之家",
        "sales_count": 32000,
        "monthly_sales": 5600,
    },
    {
        "title": "法式复古碎花连衣裙女夏温柔风收腰显瘦长裙",
        "category": "女装",
        "sub_category": "连衣裙",
        "price": 168.00,
        "original_price": 358.00,
        "product_type": "clothing",
        "material": "雪纺",
        "brand": "衣品天成",
        "sales_count": 6700,
        "monthly_sales": 890,
    },
]

# Realistic review templates
GENUINE_REVIEW_TEMPLATES = [
    {
        "content": "身高163体重52，买的M码刚好合适。面料很舒服，垂感不错，洗了一次没有缩水。推荐！",
        "rating": 5,
    },
    {
        "content": "比想象中厚一点，颜色和图片基本一致。做工可以，线头不多。建议买大一码，我平时穿M这个M有点紧。",
        "rating": 4,
    },
    {
        "content": "款式好看，适合日常通勤。质量对得起这个价格，性价比蛮高的。已经穿了半个月没有起球。",
        "rating": 5,
    },
    {
        "content": "买给女朋友的，她很喜欢。项链很精致，链子比较细但是闪亮度够，戴着洗澡也没掉色。",
        "rating": 5,
    },
    {
        "content": "材质感觉一般，这个价格也不指望是纯棉的。版型还可以，穿个样子吧。洗了一次有点褪色。",
        "rating": 3,
    },
    {
        "content": "穿了两次袖口就开线了，跟客服沟通态度很差。不值这个价，不建议购买。",
        "rating": 1,
    },
    {
        "content": "尺码标准，按照平时的码数买就行。面料偏薄，适合夏天。物流挺快的，包装完好。",
        "rating": 4,
    },
    {
        "content": "做工精细，没有异味，针脚很工整。比实体店便宜一半多，会回购的。",
        "rating": 5,
    },
]

FAKE_REVIEW_TEMPLATES = [
    {"content": "质量很好，物流很快，好评！", "rating": 5},
    {"content": "宝贝收到了，非常满意，值得购买。", "rating": 5},
    {"content": "挺好的，不错。", "rating": 5},
    {"content": "质量非常好，与卖家描述的完全一致，非常满意。", "rating": 5},
    {"content": "好评好评好评，重要的事情说三遍！", "rating": 5},
    {"content": "第二次购买了，一如既往地好。", "rating": 5},
    {"content": "挺好的，穿起来很舒服。", "rating": 5},
]

REVIEWER_NAMES = ["t**3", "匿名", "张***妈", "l**e", "w**2", "美**活", "c**y", "小**子",
                   "a**n", "李**姐", "m**o", "猫**咪"]


class MockAdapter(PlatformAdapter):
    """Mock adapter for development — returns realistic fake data."""

    platform_name = "mock"
    domain_patterns = ["mock.shop", "example.com"]

    async def extract_via_api(self, url: str) -> Optional[ProductInfo]:
        return self._generate_product(url)

    async def extract_reviews_via_api(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        return self._generate_reviews(max_pages * 20)

    async def extract_via_browser(self, url: str) -> ProductInfo:
        return self._generate_product(url)

    async def extract_reviews_via_browser(self, url: str, max_pages: int = 10) -> list[ReviewInfo]:
        return self._generate_reviews(max_pages * 20)

    async def extract_seller_info(self, url: str) -> Optional[SellerInfo]:
        return SellerInfo(
            platform="mock",
            platform_seller_id="mock_shop_001",
            name="Mock优选店铺",
            rating=4.8,
            description_match=4.7,
            service_rating=4.8,
            shipping_rating=4.9,
            store_age_days=620,
        )

    # ── Generators ─────────────────────────────────────────────

    def _generate_product(self, url: str) -> ProductInfo:
        template = random.choice(SAMPLE_PRODUCTS)
        prod_id = str(uuid.uuid4())[:12]
        return ProductInfo(
            platform="mock",
            platform_product_id=prod_id,
            url=url,
            title=template["title"],
            price=template["price"],
            original_price=template["original_price"],
            main_image_url=f"https://picsum.photos/seed/{prod_id}/400/400",
            images=[f"https://picsum.photos/seed/{prod_id}_{i}/400/400" for i in range(5)],
            category=template["category"],
            sub_category=template["sub_category"],
            product_type=template["product_type"],
            specs={"品牌": template["brand"], "材质": template["material"]},
            size_chart={
                "S": {"bust": 84, "length": 95, "waist": 66},
                "M": {"bust": 88, "length": 97, "waist": 70},
                "L": {"bust": 92, "length": 99, "waist": 74},
                "XL": {"bust": 96, "length": 101, "waist": 78},
            },
            material=template["material"],
            brand=template["brand"],
            sales_count=template["sales_count"],
            monthly_sales=template["monthly_sales"],
        )

    def _generate_reviews(self, count: int) -> list[ReviewInfo]:
        """Generate a mix of genuine and fake reviews."""
        reviews = []
        now = datetime.now()

        for i in range(count):
            # 60% genuine, 30% fake, 10% mixed
            roll = random.random()
            if roll < 0.6:
                template = random.choice(GENUINE_REVIEW_TEMPLATES)
                is_fake = False
            elif roll < 0.9:
                template = random.choice(FAKE_REVIEW_TEMPLATES)
                is_fake = True
            else:
                # Mixed: genuine template with suspicious timing
                template = random.choice(GENUINE_REVIEW_TEMPLATES)
                is_fake = False

            review_date = now - timedelta(
                days=random.randint(0, 180),
                hours=random.randint(0, 23)
            )
            has_follow_up = random.random() < 0.15  # 15% have follow-up reviews
            has_images = random.random() < 0.3 and not is_fake  # Fake reviews rarely have images

            reviews.append(ReviewInfo(
                rating=template["rating"] if not is_fake else 5,
                content=template["content"],
                images=[f"https://picsum.photos/seed/review_{i}/200/200"] if has_images else [],
                is_follow_up=has_follow_up,
                follow_up_content="穿过一周了，质量确实不错，没有变形。" if has_follow_up else None,
                follow_up_days=random.randint(7, 60) if has_follow_up else None,
                reviewer_name=random.choice(REVIEWER_NAMES),
                reviewer_level=random.choice(["vip1", "vip2", "vip3", "vip4", None]),
                is_anonymous=random.random() < 0.3,
                review_date=review_date,
                helpful_count=random.randint(0, 50) if not is_fake else 0,
                sku_info=f"颜色:{random.choice(['黑色','白色','灰色'])};尺码:{random.choice(['S','M','L','XL'])}",
            ))

        return reviews
