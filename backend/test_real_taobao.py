"""
测试真实淘宝商品抓取
Usage: python test_real_taobao.py <淘宝商品链接>

首次运行建议设置环境变量让浏览器可见:
  set PLAYWRIGHT_HEADLESS=false
  python test_real_taobao.py https://item.taobao.com/item.htm?id=XXXXX

如果遇到登录墙，浏览器会打开，手动扫码/登录后，Cookie 会被保存。
后续运行可以切回头部模式。
"""

import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from app.adapters.taobao import TaobaoAdapter, HAS_PLAYWRIGHT


async def main():
    if not HAS_PLAYWRIGHT:
        print("❌ Playwright 未安装!")
        print("   请运行: pip install playwright && playwright install chromium")
        return

    if len(sys.argv) < 2:
        print("用法: python test_real_taobao.py <淘宝链接>")
        print("示例: python test_real_taobao.py https://item.taobao.com/item.htm?id=123456789")
        return

    url = sys.argv[1]
    adapter = TaobaoAdapter()

    print("=" * 60)
    print("🔍 淘宝商品抓取测试")
    print("=" * 60)
    print(f"\n📎 链接: {url}")

    # 1. Product info
    print("\n📦 正在获取商品信息...")
    try:
        product = await adapter.extract_product_info(url)
        print(f"   标题: {product.title}")
        print(f"   价格: ¥{product.price or '?'}")
        print(f"   原价: ¥{product.original_price or '?'}")
        print(f"   平台ID: {product.platform_product_id}")
        print(f"   图片: {product.main_image_url or '无'}")
        print(f"   类型: {product.product_type}")
    except Exception as e:
        print(f"   ❌ 商品信息获取失败: {e}")
        return

    # 2. Reviews
    print("\n💬 正在获取评论...")
    try:
        reviews = await adapter.extract_reviews(url, max_pages=2)  # Only 2 pages for test
        print(f"   获取到 {len(reviews)} 条评论")
        if reviews:
            print("\n   📝 前 5 条评论:")
            for i, r in enumerate(reviews[:5], 1):
                print(f"   [{i}] {'⭐' * r.rating} | {r.reviewer_name}")
                print(f"       {r.content[:100]}...")
                if r.sku_info:
                    print(f"       规格: {r.sku_info}")
                if r.images:
                    print(f"       晒图: {len(r.images)} 张")
                print()
    except Exception as e:
        print(f"   ❌ 评论获取失败: {e}")

    # 3. Seller
    print("\n🏪 正在获取店铺信息...")
    try:
        seller = await adapter.extract_seller_info(url)
        if seller:
            print(f"   店铺: {seller.name}")
            print(f"   评分: {seller.rating}")
            print(f"   描述相符: {seller.description_match}")
    except Exception as e:
        print(f"   ❌ 店铺信息获取失败: {e}")

    print("\n" + "=" * 60)
    print("✅ 测试完成")


if __name__ == "__main__":
    asyncio.run(main())
