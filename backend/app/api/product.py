"""Product API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.models import get_db

router = APIRouter()


@router.get("/products/{product_id}")
async def get_product(product_id: str, db: AsyncSession = Depends(get_db)):
    """Get product details."""
    result = await db.execute(
        text("SELECT * FROM products WHERE id = :pid"), {"pid": product_id}
    )
    row = result.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="商品不存在")

    p = dict(row._mapping)

    # Count reviews
    count_result = await db.execute(
        text("SELECT COUNT(*) FROM reviews WHERE product_id = :pid"), {"pid": product_id}
    )
    total_reviews = count_result.scalar()

    return {
        "id": p["id"],
        "title": p["title"],
        "url": p["url"],
        "platform": p["platform"],
        "price": p["price"],
        "original_price": p["original_price"],
        "main_image_url": p["main_image_url"],
        "images": p["images"],
        "category": f"{p['category']} / {p['sub_category']}" if p.get("sub_category") else p.get("category"),
        "product_type": p["product_type"],
        "material": p.get("material"),
        "brand": p.get("brand"),
        "sales_count": p.get("sales_count"),
        "monthly_sales": p.get("monthly_sales"),
        "size_chart": p.get("size_chart"),
        "specs": p.get("specs"),
        "total_reviews": total_reviews,
        "crawled_at": p["crawled_at"].isoformat() if p.get("crawled_at") else None,
    }


@router.get("/products/search")
async def search_products(
    q: str = Query(""),
    platform: str = Query(None),
    product_type: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Search analyzed products."""
    sql = "SELECT * FROM products WHERE 1=1"
    params = {}

    if q:
        sql += " AND title LIKE :q"
        params["q"] = f"%{q}%"
    if platform:
        sql += " AND platform = :platform"
        params["platform"] = platform
    if product_type:
        sql += " AND product_type = :ptype"
        params["ptype"] = product_type

    sql += " ORDER BY crawled_at DESC LIMIT :limit"
    params["limit"] = limit

    result = await db.execute(text(sql), params)
    rows = result.fetchall()

    return {
        "count": len(rows),
        "products": [
            {
                "id": r.id,
                "title": r.title,
                "platform": r.platform,
                "price": r.price,
                "product_type": r.product_type,
                "main_image_url": r.main_image_url,
                "crawled_at": r.crawled_at.isoformat() if r.crawled_at else None,
            }
            for r in rows
        ]
    }


@router.get("/history")
async def get_analysis_history(
    user_id: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Get analysis history."""
    sql = "SELECT * FROM analysis_results ORDER BY created_at DESC LIMIT :limit"
    params = {"limit": limit}

    if user_id:
        sql = "SELECT * FROM analysis_results WHERE user_id = :uid ORDER BY created_at DESC LIMIT :limit"
        params = {"uid": user_id, "limit": limit}

    result = await db.execute(text(sql), params)
    rows = result.fetchall()

    return {
        "count": len(rows),
        "history": [
            {
                "id": r.id,
                "task_id": r.task_id,
                "verdict": r.verdict,
                "overall_score": r.overall_score,
                "summary": r.summary,
                "risks": r.risks,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }
