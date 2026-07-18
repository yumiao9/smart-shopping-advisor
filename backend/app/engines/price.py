"""Price intelligence analysis engine.

Performs:
1. Price reasonability analysis (is this a good deal?)
2. Cross-platform price comparison (same product on different platforms)
3. Historical price tracking
"""

from datetime import datetime
from typing import Optional


class PriceAnalyzer:
    """Analyzes product pricing and gives value assessments."""

    # Category average price ranges (reference data)
    CATEGORY_RANGES = {
        "女装": {"T恤": (30, 150), "裤子": (60, 300), "连衣裙": (80, 500), "外套": (150, 800)},
        "男装": {"T恤": (30, 200), "裤子": (80, 400), "外套": (200, 1000)},
        "饰品": {"项链": (20, 300), "戒指": (15, 500), "手链": (20, 200), "耳环": (10, 150)},
        "鞋": {"运动鞋": (100, 800), "靴子": (150, 600)},
    }

    # Material benchmark prices
    MATERIAL_BENCHMARKS = {
        "925银": (50, 300),
        "18K金": (300, 5000),
        "纯银": (30, 200),
        "合金": (10, 100),
        "铜镀金": (20, 150),
        "纯棉": (30, 200),
        "真丝": (100, 800),
        "羊毛": (150, 1000),
        "羊绒": (300, 3000),
    }

    @classmethod
    def analyze(
        cls,
        current_price: float,
        original_price: Optional[float],
        category: Optional[str],
        sub_category: Optional[str],
        material: Optional[str],
        product_type: str,
        price_history: Optional[list[dict]] = None,
        cross_platform_prices: Optional[list[dict]] = None,
    ) -> dict:
        """Comprehensive price analysis.

        Returns a dict with scores, assessments, and recommendations.
        """
        analyses = []

        # 1. Discount analysis
        discount_analysis = cls._analyze_discount(current_price, original_price)
        analyses.append(discount_analysis)

        # 2. Category benchmark
        category_analysis = cls._analyze_category(current_price, category, sub_category)
        analyses.append(category_analysis)

        # 3. Material benchmark (for accessories especially)
        if material and product_type == "accessory":
            material_analysis = cls._analyze_material(current_price, material)
            analyses.append(material_analysis)

        # 4. Historical price analysis
        if price_history:
            history_analysis = cls._analyze_history(current_price, price_history)
            analyses.append(history_analysis)

        # 5. Cross-platform comparison
        if cross_platform_prices:
            cross_analysis = cls._analyze_cross_platform(current_price, cross_platform_prices)
            analyses.append(cross_analysis)

        # Aggregate
        score = cls._compute_price_score(analyses)
        assessment = cls._generate_assessment(score, analyses)
        is_good_deal = score >= 70

        return {
            "price_score": round(score, 1),
            "is_good_deal": is_good_deal,
            "current_price": current_price,
            "original_price": original_price,
            "discount_rate": round((1 - current_price / max(original_price, 1)) * 100, 1) if original_price else None,
            "assessment": assessment,
            "details": analyses,
            "cross_platform": cross_platform_prices or [],
            "price_history_summary": cls._summarize_history(price_history) if price_history else None,
        }

    @classmethod
    def _analyze_discount(cls, current: float, original: Optional[float]) -> dict:
        """Analyze discount reasonability."""
        if not original or original <= 0:
            return {"type": "discount", "score": 60, "note": "无原价信息，无法判断折扣力度"}

        discount_rate = (1 - current / original) * 100

        if discount_rate <= 0:
            return {"type": "discount", "score": 40, "note": "当前价格不低于原价", "discount_rate": 0}
        elif discount_rate < 10:
            return {"type": "discount", "score": 50, "note": f"折扣力度很小（{discount_rate:.0f}%），建议观望", "discount_rate": discount_rate}
        elif discount_rate < 30:
            return {"type": "discount", "score": 65, "note": f"折扣适中（{discount_rate:.0f}%），正常促销范围", "discount_rate": discount_rate}
        elif discount_rate < 50:
            return {"type": "discount", "score": 80, "note": f"折扣不错（{discount_rate:.0f}%），价格有竞争力", "discount_rate": discount_rate}
        elif discount_rate < 70:
            return {"type": "discount", "score": 70, "note": f"折扣很大（{discount_rate:.0f}%），注意判断是否为虚假原价", "discount_rate": discount_rate}
        else:
            return {"type": "discount", "score": 50, "note": f"折扣极大（{discount_rate:.0f}%），疑似虚假原价，请谨慎", "discount_rate": discount_rate}

    @classmethod
    def _analyze_category(cls, price: float, category: Optional[str], sub_category: Optional[str]) -> dict:
        """Compare price against category benchmarks."""
        if not category:
            return {"type": "category", "score": 60, "note": "无法确定品类"}

        sub_ranges = cls.CATEGORY_RANGES.get(category, {})
        if sub_category and sub_category in sub_ranges:
            low, high = sub_ranges[sub_category]
        elif sub_ranges:
            # Use average of all sub-categories
            all_lows = [r[0] for r in sub_ranges.values()]
            all_highs = [r[1] for r in sub_ranges.values()]
            low, high = sum(all_lows) / len(all_lows), sum(all_highs) / len(all_highs)
        else:
            return {"type": "category", "score": 60, "note": f"品类'{category}'暂无基准数据"}

        if price < low:
            score = 55
            note = f"价格低于{category}-{sub_category or ''}常见区间（{low}-{high}元），需注意质量"
        elif price <= high:
            position = (price - low) / max(high - low, 1)
            score = 80 - position * 20  # 80 at low end, 60 at high end
            note = f"价格在{category}-{sub_category or ''}合理区间内（{low}-{high}元）"
        else:
            score = 50
            note = f"价格高于{category}-{sub_category or ''}常见区间（{low}-{high}元），需确认品牌/材质是否支撑溢价"

        return {
            "type": "category",
            "score": score,
            "note": note,
            "category_range": f"{low}-{high}元",
        }

    @classmethod
    def _analyze_material(cls, price: float, material: str) -> dict:
        """Compare price against material benchmarks (for accessories)."""
        for mat_key, (low, high) in cls.MATERIAL_BENCHMARKS.items():
            if mat_key in material:
                if price < low:
                    return {
                        "type": "material",
                        "score": 40,
                        "note": f"价格低于{mat_key}材质常见区间（{low}-{high}元），材质标注可能不实"
                    }
                elif price <= high:
                    return {
                        "type": "material",
                        "score": 75,
                        "note": f"价格符合{mat_key}材质常见区间（{low}-{high}元）"
                    }
                else:
                    return {
                        "type": "material",
                        "score": 55,
                        "note": f"价格高于{mat_key}材质常见区间（{low}-{high}元），需确认工艺/品牌溢价"
                    }

        return {"type": "material", "score": 60, "note": f"材质'{material}'暂无基准数据"}

    @classmethod
    def _analyze_history(cls, current: float, history: list[dict]) -> dict:
        """Analyze price relative to historical data."""
        if not history:
            return {"type": "history", "score": 60, "note": "无历史价格数据"}

        prices = [h.get("price", 0) for h in history if h.get("price")]
        if not prices:
            return {"type": "history", "score": 60, "note": "历史价格数据为空"}

        hist_low = min(prices)
        hist_high = max(prices)
        hist_avg = sum(prices) / len(prices)

        if current <= hist_low:
            return {
                "type": "history",
                "score": 90,
                "note": f"当前为历史最低价！历史区间 {hist_low}-{hist_high}元，均价{hist_avg:.0f}元",
                "historical_low": hist_low,
                "historical_high": hist_high,
                "historical_avg": hist_avg,
            }
        elif current <= hist_avg * 0.9:
            return {
                "type": "history",
                "score": 75,
                "note": f"当前价格低于历史均价，历史区间 {hist_low}-{hist_high}元",
                "historical_low": hist_low,
                "historical_high": hist_high,
                "historical_avg": hist_avg,
            }
        elif current >= hist_high * 0.95:
            return {
                "type": "history",
                "score": 30,
                "note": f"当前接近历史最高价！历史区间 {hist_low}-{hist_high}元",
                "historical_low": hist_low,
                "historical_high": hist_high,
                "historical_avg": hist_avg,
            }
        else:
            return {
                "type": "history",
                "score": 55,
                "note": f"当前价格处于历史中位，历史区间 {hist_low}-{hist_high}元",
                "historical_low": hist_low,
                "historical_high": hist_high,
                "historical_avg": hist_avg,
            }

    @classmethod
    def _analyze_cross_platform(cls, current: float, cross: list[dict]) -> dict:
        """Compare with same product on other platforms."""
        prices = [(p.get("platform", ""), p.get("price", 0)) for p in cross if p.get("price")]
        if not prices:
            return {"type": "cross_platform", "score": 60, "note": "暂无跨平台数据"}

        min_price = min(p[1] for p in prices)
        min_platform = [p[0] for p in prices if p[1] == min_price][0]

        if current <= min_price:
            return {
                "type": "cross_platform",
                "score": 85,
                "note": f"当前平台价格最低（{current}元），优于其他{len(prices)}个平台"
            }
        else:
            diff_pct = (current - min_price) / max(min_price, 1) * 100
            return {
                "type": "cross_platform",
                "score": max(30, 80 - diff_pct),
                "note": f"当前平台贵{diff_pct:.0f}%，{min_platform}最低{min_price}元",
                "lowest_platform": min_platform,
                "lowest_price": min_price,
            }

    @classmethod
    def _compute_price_score(cls, analyses: list[dict]) -> float:
        """Compute weighted price score from all analyses."""
        weights = {
            "discount": 0.25,
            "category": 0.25,
            "material": 0.15,
            "history": 0.20,
            "cross_platform": 0.15,
        }
        total_weight = 0
        weighted_sum = 0

        for a in analyses:
            w = weights.get(a["type"], 0.15)
            weighted_sum += a["score"] * w
            total_weight += w

        return weighted_sum / max(total_weight, 1) if total_weight > 0 else 60

    @classmethod
    def _generate_assessment(cls, score: float, analyses: list[dict]) -> str:
        """Generate human-readable price assessment."""
        if score >= 80:
            return "价格非常合理，当前是好价，值得入手"
        elif score >= 65:
            return "价格合理，正常市场价范围，可以购买"
        elif score >= 50:
            return "价格一般，建议货比三家或多观望一下"
        else:
            return "价格不太合理，建议等待降价或寻找替代品"

    @classmethod
    def _summarize_history(cls, history: list[dict]) -> dict:
        """Summarize price history."""
        prices = [h.get("price", 0) for h in history if h.get("price")]
        if not prices:
            return {}
        return {
            "lowest": min(prices),
            "highest": max(prices),
            "average": sum(prices) / len(prices),
            "data_points": len(prices),
        }
