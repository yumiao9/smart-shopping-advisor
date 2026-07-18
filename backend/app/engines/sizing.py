"""Size and fit recommendation engine.

For clothing: matches body measurements to size charts, adjusted by review feedback.
For accessories: checks ring size, wrist/neck measurements, material allergies.
"""

from collections import Counter
from typing import Optional


class SizingEngine:
    """Recommends product size based on user profile and product data."""

    # Standard size ordering
    SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL", "2XL", "3XL", "4XL"]
    NUMERIC_SIZES = ["0", "2", "4", "6", "8", "10", "12", "14", "16"]

    # Sizing bias keywords from reviews
    RUNS_SMALL_KEYWORDS = ["偏小", "买大", "小了", "紧", "太紧", "偏紧", "偏窄", "尺码小"]
    RUNS_LARGE_KEYWORDS = ["偏大", "买小", "大了", "松", "太松", "偏松", "偏宽", "尺码大"]
    TRUE_TO_SIZE_KEYWORDS = ["刚好", "合适", "标准", "正常", "正好", "尺码准", "尺码标准", "码正"]

    @classmethod
    def recommend(
        cls,
        product_type: str,
        user_profile: dict,
        size_chart: Optional[dict],
        reviews_content: list[str],
        product_title: str = "",
    ) -> dict:
        """Main recommendation method.

        Args:
            product_type: 'clothing', 'accessory', 'shoes', 'bag'
            user_profile: user body measurements and preferences
            size_chart: product size chart {size: {bust, length, waist, ...}}
            reviews_content: list of review texts mentioning sizing
            product_title: product title for context

        Returns:
            dict with recommended_size, confidence, reasoning, warnings
        """
        if product_type == "accessory":
            return cls._recommend_accessory(user_profile, product_title, reviews_content)
        elif product_type == "shoes":
            return cls._recommend_shoes(user_profile, product_title, reviews_content)
        else:
            return cls._recommend_clothing(user_profile, size_chart, reviews_content)

    # ── Clothing ──────────────────────────────────────────────

    @classmethod
    def _recommend_clothing(
        cls,
        user: dict,
        size_chart: Optional[dict],
        reviews: list[str],
    ) -> dict:
        """Recommend clothing size."""
        if not size_chart:
            # No size chart — rely purely on review feedback
            sizing_bias, confidence = cls._analyze_sizing_feedback(reviews)
            return {
                "recommended_size": None,
                "confidence": min(confidence, 40),
                "reasoning": f"该商品未提供尺码表，根据评论反馈：{sizing_bias}",
                "sizing_bias": sizing_bias,
                "method": "review_only",
                "warnings": ["无尺码表，建议参考评论中相似身材买家的反馈"],
            }

        # 1. Match body measurements to size chart
        candidate_size, match_details = cls._match_measurements(user, size_chart)

        # 2. Analyze review sizing feedback
        sizing_bias, bias_strength = cls._analyze_sizing_feedback(reviews)

        # 3. Adjust for sizing bias
        adjusted_size = cls._adjust_for_bias(candidate_size, sizing_bias, bias_strength)

        # 4. Adjust for user fit preference
        final_size = cls._adjust_for_preference(adjusted_size, user.get("fit_preference", "regular"))

        # 5. Build reasoning
        reasoning_parts = []
        if match_details:
            reasoning_parts.append(
                f"根据您的身体数据（胸围{user.get('bust_cm', '?')}cm, "
                f"腰围{user.get('waist_cm', '?')}cm），基础匹配为{candidate_size}码"
            )
        if sizing_bias != "标准":
            reasoning_parts.append(f"评论反馈该款{sizing_bias}（{bias_strength}%的评论提到）")
        if final_size != candidate_size:
            reasoning_parts.append(f"建议选择{final_size}码")

        return {
            "recommended_size": final_size,
            "confidence": cls._compute_confidence(match_details, bias_strength),
            "reasoning": "；".join(reasoning_parts) if reasoning_parts else "数据不足，无法给出准确建议",
            "base_size": candidate_size,
            "sizing_bias": sizing_bias,
            "bias_strength": bias_strength,
            "method": "measurement + review",
            "match_details": match_details,
            "warnings": cls._generate_warnings(final_size, user, sizing_bias),
        }

    @classmethod
    def _match_measurements(cls, user: dict, size_chart: dict) -> tuple[Optional[str], list[dict]]:
        """Match user measurements against size chart. Returns (best_size, details)."""
        bust = user.get("bust_cm")
        waist = user.get("waist_cm")
        hip = user.get("hip_cm")
        height = user.get("height_cm")

        if not any([bust, waist, hip]):
            return None, []

        best_size = None
        best_score = float("inf")
        details = []

        for size, measurements in size_chart.items():
            if not isinstance(measurements, dict):
                continue

            diffs = []
            for key, user_val in [("bust", bust), ("waist", waist), ("hip", hip)]:
                chart_val = measurements.get(key)
                if user_val and chart_val:
                    diff = abs(user_val - chart_val)
                    diffs.append({"measurement": key, "user": user_val, "chart": chart_val, "diff": diff})

            if diffs:
                avg_diff = sum(d["diff"] for d in diffs) / len(diffs)
                if avg_diff < best_score:
                    best_score = avg_diff
                    best_size = size
                details.append({"size": size, "avg_diff": avg_diff, "diffs": diffs})

        return best_size, sorted(details, key=lambda d: d["avg_diff"]) if details else []

    @classmethod
    def _analyze_sizing_feedback(cls, reviews: list[str]) -> tuple[str, float]:
        """Analyze review text for sizing bias. Returns (bias_label, strength_pct)."""
        if not reviews:
            return "标准", 0

        small_count = 0
        large_count = 0
        true_count = 0

        for text in reviews:
            if not text:
                continue
            if any(kw in text for kw in cls.RUNS_SMALL_KEYWORDS):
                small_count += 1
            if any(kw in text for kw in cls.RUNS_LARGE_KEYWORDS):
                large_count += 1
            if any(kw in text for kw in cls.TRUE_TO_SIZE_KEYWORDS):
                true_count += 1

        total = max(small_count + large_count + true_count, 1)

        if small_count > large_count and small_count > true_count:
            return "偏小", round(small_count / total * 100, 1)
        elif large_count > small_count and large_count > true_count:
            return "偏大", round(large_count / total * 100, 1)
        else:
            return "标准", round(true_count / total * 100, 1) if true_count else 0

    @classmethod
    def _adjust_for_bias(cls, size: Optional[str], bias: str, strength: float) -> Optional[str]:
        """Adjust size recommendation based on review sizing bias."""
        if not size or strength < 30:
            return size

        if bias == "偏小":
            return cls._size_up(size)
        elif bias == "偏大":
            return cls._size_down(size)
        return size

    @classmethod
    def _adjust_for_preference(cls, size: Optional[str], preference: str) -> Optional[str]:
        """Adjust for user fit preference."""
        if not size:
            return size
        if preference == "loose":
            return cls._size_up(size)
        elif preference == "tight":
            return cls._size_down(size)
        return size

    @classmethod
    def _size_up(cls, size: str) -> str:
        """Get one size larger."""
        if size in cls.SIZE_ORDER:
            idx = cls.SIZE_ORDER.index(size)
            if idx < len(cls.SIZE_ORDER) - 1:
                return cls.SIZE_ORDER[idx + 1]
        return size

    @classmethod
    def _size_down(cls, size: str) -> str:
        """Get one size smaller."""
        if size in cls.SIZE_ORDER:
            idx = cls.SIZE_ORDER.index(size)
            if idx > 0:
                return cls.SIZE_ORDER[idx - 1]
        return size

    @classmethod
    def _compute_confidence(cls, match_details: list, bias_strength: float) -> float:
        """Compute overall confidence in size recommendation."""
        confidence = 50

        # Better match = higher confidence
        if match_details:
            best_diff = match_details[0]["avg_diff"]
            if best_diff <= 2:
                confidence += 20
            elif best_diff <= 5:
                confidence += 10

        # Strong review bias signal adds confidence
        if bias_strength > 50:
            confidence += 15
        elif bias_strength > 30:
            confidence += 8

        return min(95, confidence)

    @classmethod
    def _generate_warnings(cls, size: Optional[str], user: dict, bias: str) -> list[str]:
        """Generate sizing warnings."""
        warnings = []
        if not size:
            warnings.append("尺码信息不足，建议咨询客服")
        if bias == "偏小":
            warnings.append("多数买家反映该款偏小，建议买大一号")
        elif bias == "偏大":
            warnings.append("多数买家反映该款偏大，建议买小一号")

        # Height-based warnings for very tall/short users
        height = user.get("height_cm")
        if height and height > 175:
            warnings.append("您身高较高，建议关注衣长/袖长数据")
        elif height and height < 155:
            warnings.append("您身高较矮，建议关注衣长是否过长")

        return warnings

    # ── Accessories ────────────────────────────────────────────

    @classmethod
    def _recommend_accessory(
        cls,
        user: dict,
        product_title: str,
        reviews: list[str],
    ) -> dict:
        """Recommend for accessories (rings, bracelets, necklaces)."""
        recommendations = []
        warnings = []

        # Ring
        if any(kw in product_title for kw in ["戒指", "指环"]):
            ring_size = user.get("ring_size")
            if ring_size:
                recommendations.append(f"您的戒指圈号为{ring_size}号，请确认商品可选此尺寸")
            else:
                warnings.append("未设置戒指圈号，建议测量后再购买")

        # Bracelet
        if any(kw in product_title for kw in ["手链", "手镯", "手环"]):
            wrist = user.get("wrist_cm")
            if wrist:
                recommendations.append(f"您的手腕围为{wrist}cm，请选择合适长度的手链")
            else:
                warnings.append("未设置手腕围，建议测量后再购买")

        # Necklace
        if any(kw in product_title for kw in ["项链", "吊坠", "锁骨链", "颈链"]):
            neck = user.get("neck_cm")
            if neck:
                recommendations.append(f"您的颈围为{neck}cm，建议选择合适长度的项链")
            else:
                warnings.append("未设置颈围，建议测量后再购买")

        # Material allergy
        if user.get("metal_allergy"):
            avoid = user.get("avoid_materials", [])
            for material in avoid:
                if material in product_title:
                    warnings.append(f"⚠️ 该商品含{material}，您标注了金属过敏，请谨慎购买！")

        # Check review feedback for accessory quality
        quality_issues = cls._extract_accessory_issues(reviews)

        return {
            "recommended_size": None,  # Accessories use specific measurements, not S/M/L
            "confidence": 60,
            "reasoning": "；".join(recommendations) if recommendations else "饰品无需尺码推荐",
            "details": recommendations,
            "warnings": warnings + quality_issues,
            "method": "accessory_specialized",
        }

    @classmethod
    def _extract_accessory_issues(cls, reviews: list[str]) -> list[str]:
        """Extract accessory-specific quality issues from reviews."""
        issues = []
        all_text = " ".join(reviews)

        if any(kw in all_text for kw in ["掉色", "褪色", "变黑", "发黑", "氧化"]):
            issues.append("有买家反映该饰品会褪色/氧化")
        if any(kw in all_text for kw in ["过敏", "红肿", "痒", "发炎"]):
            issues.append("⚠️ 有买家反映佩戴后过敏")
        if any(kw in all_text for kw in ["断了", "断了", "断裂", "掉钻", "掉了"]):
            issues.append("有买家反映饰品存在质量问题（断裂/掉钻）")

        return issues

    # ── Shoes ──────────────────────────────────────────────────

    @classmethod
    def _recommend_shoes(
        cls,
        user: dict,
        product_title: str,
        reviews: list[str],
    ) -> dict:
        """Recommend shoe size."""
        shoe_size = user.get("shoe_size")
        if not shoe_size:
            return {
                "recommended_size": None,
                "confidence": 0,
                "reasoning": "未设置鞋码，无法推荐",
                "warnings": ["请先设置您的鞋码"],
                "method": "none",
            }

        sizing_bias, strength = cls._analyze_sizing_feedback(reviews)

        return {
            "recommended_size": str(shoe_size),
            "confidence": 60 + strength * 0.3,
            "reasoning": f"您的鞋码为{shoe_size}，该款{sizing_bias}" if sizing_bias != "标准" else f"您的鞋码为{shoe_size}",
            "sizing_bias": sizing_bias,
            "warnings": [f"该款{sizing_bias}，建议{sizing_bias}时调整"] if sizing_bias != "标准" else [],
            "method": "user_profile",
        }
