"""Analysis service — orchestrates the full product analysis pipeline."""

import json
import uuid
from datetime import datetime
from typing import Optional, Callable, Awaitable

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.adapters.router import router as adapter_router
from app.engines.review import ReviewAnalyzer
from app.engines.price import PriceAnalyzer
from app.engines.sizing import SizingEngine
from app.engines.recommender import RecommendationEngine
from app.models.task import AnalysisTask, AnalysisResult


def _iso(val):
    """Safely convert datetime/string to ISO format."""
    if val is None:
        return None
    if isinstance(val, datetime):
        return val.isoformat()
    if isinstance(val, str):
        return val
    return str(val)


def _j(val):
    """Convert Python list/dict to JSON string for SQLite compatibility."""
    if val is None:
        return None
    if isinstance(val, (list, dict)):
        return json.dumps(val, ensure_ascii=False)
    return val


def _p(val):
    """Parse a JSON string back to Python object, or return as-is."""
    if val is None:
        return None
    if isinstance(val, str) and val.strip().startswith(("{", "[")):
        try:
            return json.loads(val)
        except (json.JSONDecodeError, ValueError):
            return val
    return val


class AnalysisService:
    """Orchestrates the full product analysis pipeline."""

    def __init__(self):
        self.review_analyzer = ReviewAnalyzer()
        self.price_analyzer = PriceAnalyzer()
        self.sizing_engine = SizingEngine()
        self.recommendation_engine = RecommendationEngine()

    async def _emit(self, cb, *args):
        """Safely call a progress callback (sync or async)."""
        if not cb:
            return
        result = cb(*args)
        if result is not None and hasattr(result, '__await__'):
            await result

    async def run_pipeline(
        self,
        db: AsyncSession,
        product_url: str,
        user_id: Optional[str] = None,
        user_profile_override: Optional[dict] = None,
        progress_callback: Optional[Callable] = None,
        task_id: Optional[str] = None,
        extracted_data: Optional[dict] = None,
    ) -> dict:
        """Execute the full analysis pipeline.

        If extracted_data is provided (from browser extension), skip browser scraping.
        """
        tid = task_id or str(uuid.uuid4())
        uid = user_id or str(uuid.uuid4())

        # Create or reuse task record
        if task_id:
            await db.execute(
                text("UPDATE analysis_tasks SET status='FETCHING_PRODUCT', user_id=:uid WHERE id=:id"),
                {"uid": uid, "id": tid}
            )
        else:
            db.add(AnalysisTask(id=tid, user_id=uid, product_url=product_url, status="FETCHING_PRODUCT"))
        await db.commit()

        async def step(status: str, progress: float, msg: str = ""):
            """Update task progress in DB."""
            await db.execute(
                text("UPDATE analysis_tasks SET status=:s, progress=:p, current_step=:m WHERE id=:id"),
                {"s": status, "p": progress, "m": msg, "id": tid}
            )
            await db.commit()
            await self._emit(progress_callback, tid, status, progress, msg)

        try:
            # ── Step 1 & 2: Get product + reviews ──────────────
            adapter = None
            pid = str(uuid.uuid4())

            if extracted_data and extracted_data.get("title"):
                # Use pre-extracted data from browser extension
                await step("FETCHING_PRODUCT", 0.10, "使用浏览器插件提取的数据...")
                ed = extracted_data
                from app.adapters.base import ProductInfo
                pinfo = ProductInfo(
                    platform=ed.get("platform", "taobao"),
                    platform_product_id=str(hash(product_url))[:12],
                    url=product_url,
                    title=ed.get("title", ""),
                    price=ed.get("price"),
                    original_price=ed.get("original_price"),
                    main_image_url=ed.get("main_image_url", ""),
                    category=ed.get("category", ""),
                    product_type="clothing",
                )
                platform = pinfo.platform
                await db.execute(text("""
                    INSERT INTO products (id, platform, platform_product_id, url, title,
                        price, original_price, main_image_url, images, category,
                        product_type, specs, size_chart, material, brand, sales_count,
                        crawled_at)
                    VALUES (:id, :pf, :ppid, :url, :t, :pr, :opr, :img, :imgs, :cat,
                        :pt, :sp, :sz, :mat, :br, :sc, :now)
                """), {
                    "id": pid, "pf": platform, "ppid": str(hash(product_url))[:12],
                    "url": product_url, "t": ed.get("title", ""),
                    "pr": ed.get("price"), "opr": ed.get("original_price"),
                    "img": ed.get("main_image_url", ""), "imgs": _j([]),
                    "cat": ed.get("category", ""), "pt": "clothing",
                    "sp": _j({}), "sz": _j({}),
                    "mat": None, "br": None, "sc": None,
                    "now": datetime.utcnow(),
                })

                # Reviews from extension
                ext_reviews = ed.get("reviews", []) or []
                if ext_reviews:
                    await step("FETCHING_REVIEWS", 0.30, f"插件提取了{len(ext_reviews)}条评论...")
                for rv in ext_reviews:
                    await db.execute(text("""
                        INSERT INTO reviews (id, product_id, rating, content, images,
                            is_follow_up, is_anonymous, helpful_count,
                            reviewer_name, crawled_at)
                        VALUES (:id, :pid, :r, :c, :imgs,
                            :fu, :ia, :hc,
                            :rn, :now)
                    """), {
                        "id": str(uuid.uuid4()), "pid": pid,
                        "r": rv.get("rating", 5),
                        "c": rv.get("content", ""), "imgs": _j([]),
                        "fu": False, "ia": False, "hc": 0,
                        "rn": rv.get("reviewer", ""), "now": datetime.utcnow(),
                    })
                await db.commit()

                # Build ReviewInfo objects from extension data
                from app.adapters.base import ReviewInfo as RI
                review_objs = [RI(
                    rating=max(min(rv.get("rating", 5) or 5, 5), 1),
                    content=rv.get("content", ""),
                    reviewer_name=rv.get("reviewer", ""),
                ) for rv in ext_reviews]
                review_texts = [r.content for r in review_objs]

            else:
                # No extracted data — scrape from platform
                await step("FETCHING_PRODUCT", 0.05, "正在识别商品平台...")
                adapter = adapter_router.resolve(product_url)
                await step("FETCHING_PRODUCT", 0.10, f"正在从{adapter.platform_name}获取商品信息...")

                pinfo = await adapter.extract_product_info(product_url)
                platform = pinfo.platform
                await db.execute(text("""
                    INSERT INTO products (id, platform, platform_product_id, url, title, price,
                        original_price, main_image_url, images, category, sub_category,
                        product_type, specs, size_chart, material, brand, sales_count,
                        monthly_sales, crawled_at)
                    VALUES (:id, :pf, :ppid, :url, :t, :pr, :opr, :img, :imgs, :cat, :scat,
                        :pt, :sp, :sz, :mat, :br, :sc, :ms, :now)
                """), {
                    "id": pid, "pf": pinfo.platform, "ppid": pinfo.platform_product_id,
                    "url": product_url, "t": pinfo.title, "pr": pinfo.price,
                    "opr": pinfo.original_price, "img": pinfo.main_image_url,
                    "imgs": _j(pinfo.images or []), "cat": pinfo.category,
                    "scat": pinfo.sub_category, "pt": pinfo.product_type,
                    "sp": _j(pinfo.specs or {}), "sz": _j(pinfo.size_chart or {}),
                    "mat": pinfo.material, "br": pinfo.brand,
                    "sc": pinfo.sales_count, "ms": pinfo.monthly_sales,
                    "now": datetime.utcnow(),
                })

                await step("FETCHING_REVIEWS", 0.25, "正在获取商品评论...")
                reviews_info = await adapter.extract_reviews(product_url)
                for ri in reviews_info:
                    await db.execute(text("""
                        INSERT INTO reviews (id, product_id, rating, content, images,
                            is_follow_up, follow_up_content, follow_up_days,
                            reviewer_name, reviewer_level, is_anonymous,
                            review_date, helpful_count, sku_info, crawled_at)
                        VALUES (:id, :pid, :r, :c, :imgs, :fu, :fuc, :fud,
                            :rn, :rl, :ia, :rd, :hc, :sku, :now)
                    """), {
                        "id": str(uuid.uuid4()), "pid": pid, "r": ri.rating,
                        "c": ri.content, "imgs": _j(ri.images or []),
                        "fu": ri.is_follow_up, "fuc": ri.follow_up_content,
                        "fud": ri.follow_up_days, "rn": ri.reviewer_name,
                        "rl": ri.reviewer_level, "ia": ri.is_anonymous,
                        "rd": ri.review_date, "hc": ri.helpful_count,
                        "sku": ri.sku_info, "now": datetime.utcnow(),
                    })
                await db.commit()
                review_texts = [r.content for r in reviews_info]
                review_objs = reviews_info

            await db.commit()
            await step("FETCHING_REVIEWS", 0.40, f"获取了{len(review_objs)}条评论")

            # ── Step 3: Analyze reviews ────────────────────────
            await step("ANALYZING_REVIEWS", 0.45, "正在分析评论真实性...")
            review_texts = [r.content for r in review_objs]

            batch_results = ReviewAnalyzer.analyze_batch(list(review_objs))
            review_summary = ReviewAnalyzer.compute_overall_authenticity(batch_results)
            await step("ANALYZING_REVIEWS", 0.55, "评论分析完成")

            # ── Step 4: Analyze price ──────────────────────────
            await step("COMPARING_PRICES", 0.60, "正在分析价格...")
            price_analysis = PriceAnalyzer.analyze(
                current_price=pinfo.price or 0,
                original_price=pinfo.original_price,
                category=pinfo.category,
                sub_category=pinfo.sub_category,
                material=pinfo.material,
                product_type=pinfo.product_type,
            )
            await step("COMPARING_PRICES", 0.70, "价格分析完成")

            # ── Step 5: Size recommendation ────────────────────
            await step("COMPUTING_SIZE", 0.75, "正在计算尺码推荐...")

            profile_dict = user_profile_override or {}
            if not profile_dict and user_id:
                r = await db.execute(
                    text("SELECT * FROM user_profiles WHERE user_id = :uid"), {"uid": user_id}
                )
                row = r.fetchone()
                if row:
                    profile_dict = dict(row._mapping)

            size_recommendation = SizingEngine.recommend(
                product_type=pinfo.product_type,
                user_profile=profile_dict,
                size_chart=pinfo.size_chart,
                reviews_content=review_texts,
                product_title=pinfo.title,
            )
            await step("COMPUTING_SIZE", 0.85, "尺码推荐完成")

            # ── Step 6: Final recommendation ───────────────────
            await step("GENERATING_RECOMMENDATION", 0.90, "正在生成最终建议...")

            # Get seller info (from extension data or browser)
            if extracted_data and extracted_data.get("seller_name"):
                seller_data = {
                    "name": extracted_data.get("seller_name", "未知"),
                    "rating": 4.5,
                    "description_match": 4.5,
                }
            elif adapter is not None:
                seller_info = await adapter.extract_seller_info(product_url)
                seller_data = {
                    "name": seller_info.name if seller_info else "未知",
                    "rating": seller_info.rating if seller_info else None,
                    "description_match": seller_info.description_match if seller_info else None,
                }
            else:
                seller_data = {"name": "未知", "rating": 4.5, "description_match": 4.5}

            analysis_data = {
                "product": {
                    "title": pinfo.title, "category": pinfo.category,
                    "sub_category": pinfo.sub_category, "product_type": pinfo.product_type,
                    "price": pinfo.price, "original_price": pinfo.original_price,
                    "platform": pinfo.platform, "material": pinfo.material,
                    "brand": pinfo.brand, "monthly_sales": pinfo.monthly_sales,
                },
                "user_profile": profile_dict,
                "review_analysis": review_summary,
                "price_analysis": price_analysis,
                "size_recommendation": size_recommendation,
                "seller_analysis": seller_data,
            }

            try:
                recommendation = await self.recommendation_engine.recommend(analysis_data)
            except Exception as rec_err:
                logger.error(f"Recommendation crashed. analysis_data keys: {list(analysis_data.keys())}")
                for k, v in analysis_data.items():
                    logger.error(f"  {k}: type={type(v).__name__}, val={str(v)[:200]}")
                raise
            await step("GENERATING_RECOMMENDATION", 0.95, "最终建议生成完成")

            # ── Step 7: Save result ────────────────────────────
            rid = str(uuid.uuid4())
            await db.execute(text("""
                INSERT INTO analysis_results (id, task_id, user_id, product_id, verdict,
                    overall_score, dimension_scores, summary, reasoning, risks,
                    review_analysis, price_analysis, size_recommendation,
                    seller_analysis, created_at)
                VALUES (:id, :tid, :uid, :pid, :v, :os, :ds, :sum, :rea, :risks,
                    :ra, :pa, :sr, :sa, :now)
            """), {
                "id": rid, "tid": tid, "uid": uid, "pid": pid,
                "v": recommendation.get("verdict"),
                "os": recommendation.get("overall_score"),
                "ds": _j(recommendation.get("scores", {})),
                "sum": recommendation.get("summary"),
                "rea": recommendation.get("reasoning"),
                "risks": _j(recommendation.get("risks", [])),
                "ra": _j(review_summary), "pa": _j(price_analysis),
                "sr": _j(size_recommendation), "sa": _j(seller_data),
                "now": datetime.utcnow(),
            })
            await db.execute(
                text("UPDATE analysis_tasks SET status='DONE', progress=1.0, completed_at=:now WHERE id=:id"),
                {"now": datetime.utcnow(), "id": tid}
            )
            await db.commit()
            await self._emit(progress_callback, tid, "DONE", 1.0, "分析完成")

            return {
                "task_id": tid, "status": "DONE",
                "verdict": recommendation.get("verdict"),
                "overall_score": recommendation.get("overall_score"),
                "scores": recommendation.get("scores"),
                "summary": recommendation.get("summary"),
                "reasoning": recommendation.get("reasoning"),
                "risks": _j(recommendation.get("risks", [])),
                "review_analysis": review_summary,
                "price_analysis": price_analysis,
                "size_recommendation": size_recommendation,
            }

        except Exception as e:
            import traceback
            logger.error(f"Pipeline failed: {e}\n{traceback.format_exc()}")
            await db.execute(
                text("UPDATE analysis_tasks SET status='FAILED', error_message=:e, completed_at=:now WHERE id=:id"),
                {"e": str(e), "now": datetime.utcnow(), "id": tid}
            )
            await db.commit()
            await self._emit(progress_callback, tid, "FAILED", 0, f"错误: {e}")
            raise

    async def get_task_status(self, db: AsyncSession, task_id: str) -> Optional[dict]:
        """Get analysis task status."""
        r = await db.execute(
            text("SELECT * FROM analysis_tasks WHERE id = :tid"), {"tid": task_id}
        )
        row = r.fetchone()
        if not row:
            return None
        m = dict(row._mapping)
        return {
            "task_id": m["id"], "status": m["status"],
            "progress": m["progress"], "current_step": m.get("current_step"),
            "product_url": m["product_url"], "platform": m.get("platform"),
            "error_message": m.get("error_message"),
            "created_at": _iso(m.get("created_at")),
            "completed_at": _iso(m.get("completed_at")),
        }

    async def get_task_result(self, db: AsyncSession, task_id: str) -> Optional[dict]:
        """Get full analysis result."""
        r = await db.execute(
            text("SELECT * FROM analysis_tasks WHERE id = :tid"), {"tid": task_id}
        )
        task_row = r.fetchone()
        if not task_row:
            return None
        task = dict(task_row._mapping)

        r = await db.execute(
            text("SELECT * FROM analysis_results WHERE task_id = :tid"), {"tid": task_id}
        )
        row = r.fetchone()

        if row:
            rm = dict(row._mapping)
            # Get product title
            product_title = None
            pid = rm.get("product_id")
            if pid:
                pr = await db.execute(text("SELECT title FROM products WHERE id = :pid"), {"pid": pid})
                p_row = pr.fetchone()
                if p_row:
                    product_title = p_row[0]

            return {
                "task_id": task_id, "status": task["status"],
                "product_title": product_title,
                "product_url": task["product_url"],
                "platform": task.get("platform"),
                "verdict": rm.get("verdict"),
                "overall_score": rm.get("overall_score"),
                "scores": _p(rm.get("dimension_scores")),
                "summary": rm.get("summary"),
                "reasoning": rm.get("reasoning"),
                "risks": _p(rm.get("risks", [])),
                "review_analysis": _p(rm.get("review_analysis")),
                "price_analysis": _p(rm.get("price_analysis")),
                "size_recommendation": _p(rm.get("size_recommendation")),
                "created_at": _iso(task.get("created_at")),
                "completed_at": _iso(task.get("completed_at")),
            }

        return {"task_id": task_id, "status": task["status"]}


analysis_service = AnalysisService()
