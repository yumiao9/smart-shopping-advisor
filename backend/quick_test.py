"""Quick test of real Taobao scraping."""
import asyncio, sys
sys.path.insert(0, '.')
from app.adapters.taobao import TaobaoAdapter

async def test():
    a = TaobaoAdapter()
    url = 'https://item.taobao.com/item.htm?id=723531372142'
    print('Testing real Taobao URL...')
    p = await a.extract_product_info(url)
    print(f'Title: {p.title}')
    print(f'Price: {p.price}')
    print(f'Original: {p.original_price}')
    print(f'Category: {p.category}')
    print(f'Product type: {p.product_type}')

asyncio.run(test())
