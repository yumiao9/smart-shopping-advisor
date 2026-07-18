"""Review authenticity analysis engine.

Two-phase approach:
1. Rule-based quick filter: detect obvious fake reviews
2. LLM deep analysis: for reviews that rules can't confidently classify
"""

import re
import math
from collections import Counter
from datetime import datetime, timedelta
from typing import Optional

from loguru import logger

from app.adapters.base import ReviewInfo, ProductInfo


class ReviewAnalyzer:
    """Analyzes review authenticity using rule engine + optional LLM."""

    # ── Phase 1: Rule-based quick filter ───────────────────────

    # Reviews shorter than this are suspicious
    MIN_GENUINE_LENGTH = 10

    # Templates that strongly indicate fake reviews
    TEMPLATE_PATTERNS = [
        r"^(质量很好|物流很快|好评|挺好的|不错).*",
        r"^(宝贝收到了|收到了).*(满意|喜欢).*",
        r"^很好用.*",
        r"^(好评){2,}.*",
        r"^与卖家描述的完全一致.*",
        r"^(质量非常好|非常满意|非常棒).*",
    ]

    @classmethod
    def quick_filter(cls, review: ReviewInfo) -> dict:
        """Quick rule-based analysis. Returns {score: 0.0-1.0, indicators: [...], is_obvious: bool}."""
        indicators_fake = []
        indicators_genuine = []
        content = review.content.strip()

        # 1. Check for default review (no text)
        if not content:
            return {
                "authenticity_score": 0.0,
                "fake_indicators": ["默认好评（无文字）"],
                "genuine_indicators": [],
                "is_obvious_fake": True,
            }

        # 2. Length check
        if len(content) < cls.MIN_GENUINE_LENGTH:
            indicators_fake.append(f"评论过短（{len(content)}字）")
        else:
            indicators_genuine.append("评论长度正常")

        # 3. Template matching
        template_matched = False
        for pattern in cls.TEMPLATE_PATTERNS:
            if re.match(pattern, content):
                indicators_fake.append(f"疑似模板评论: 匹配模式 '{pattern}'")
                template_matched = True
                break

        # 4. Vocabulary diversity
        chars = list(content)
        unique_ratio = len(set(chars)) / max(len(chars), 1)
        if unique_ratio < 0.4 and len(content) > 20:
            indicators_fake.append(f"词汇多样性低 ({unique_ratio:.2f})")

        # 5. Contains specific details (measurements, fabric feel, size feedback)
        detail_keywords = ["cm", "厘米", "kg", "公斤", "面料", "材质", "尺码", "偏大", "偏小",
                           "起球", "掉色", "缩水", "褪色", "弹性", "透气", "柔软", "厚度"]
        detail_count = sum(1 for kw in detail_keywords if kw in content)
        if detail_count >= 2:
            indicators_genuine.append(f"包含{detail_count}个具体细节")
        elif detail_count == 0 and len(content) > 15:
            indicators_fake.append("缺乏具体产品细节")

        # 6. Rating-content consistency
        negative_words = ["不好", "差", "失望", "垃圾", "坑", "不值", "退了", "退货", "开线", "坏了"]
        positive_words = ["满意", "喜欢", "推荐", "好看", "舒服", "好", "不错", "值得", "回购"]
        neg_count = sum(1 for kw in negative_words if kw in content)
        pos_count = sum(1 for kw in positive_words if kw in content)

        if review.rating <= 2 and pos_count > neg_count:
            indicators_fake.append("低评分但内容偏正面，情感不一致")
        if review.rating >= 4 and neg_count > pos_count:
            indicators_fake.append("高评分但内容偏负面，情感不一致")

        # 7. Image presence (genuine reviews more likely have original photos)
        if review.images and len(review.images) > 0:
            indicators_genuine.append(f"有晒图({len(review.images)}张)")
        if review.is_follow_up and review.follow_up_content:
            indicators_genuine.append("有追评")

        # Compute score
        score = 0.5
        score -= len(indicators_fake) * 0.15
        score += len(indicators_genuine) * 0.10
        score = max(0.0, min(1.0, score))

        is_obvious = len(indicators_fake) >= 3 and len(indicators_genuine) == 0

        return {
            "authenticity_score": round(score, 2),
            "fake_indicators": indicators_fake,
            "genuine_indicators": indicators_genuine,
            "is_obvious_fake": is_obvious,
        }

    @classmethod
    def analyze_batch(cls, reviews: list[ReviewInfo]) -> list[dict]:
        """Run quick filter on a batch of reviews."""
        results = []
        for review in reviews:
            result = cls.quick_filter(review)
            result["review_content"] = review.content[:100]
            result["review_rating"] = review.rating
            results.append(result)
        return results

    @classmethod
    def compute_overall_authenticity(cls, results: list[dict]) -> dict:
        """Compute aggregated authenticity metrics for a product."""
        if not results:
            return {"overall_score": 0, "fake_ratio": 0, "genuine_ratio": 0}

        total = len(results)
        fake_count = sum(1 for r in results if r.get("is_obvious_fake"))
        scores = [r["authenticity_score"] for r in results]
        avg_score = sum(scores) / total

        # Weighted rating (exclude suspected fake reviews)
        genuine_reviews = [r for r in results if not r.get("is_obvious_fake")]
        if genuine_reviews:
            weighted_rating = sum(r["review_rating"] for r in genuine_reviews) / len(genuine_reviews)
        else:
            weighted_rating = 0

        # Extract pros and cons from genuine reviews
        pros, cons = cls._extract_pros_cons(genuine_reviews)

        return {
            "overall_score": round(avg_score * 100, 1),
            "total_reviews": total,
            "fake_count": fake_count,
            "fake_ratio": round(fake_count / max(total, 1) * 100, 1),
            "genuine_ratio": round((total - fake_count) / max(total, 1) * 100, 1),
            "weighted_avg_rating": round(weighted_rating, 1),
            "raw_avg_rating": round(sum(r["review_rating"] for r in results) / max(total, 1), 1),
            "review_quality_score": round(avg_score * 100, 1),
            "pros": pros[:5],
            "cons": cons[:5],
        }

    @classmethod
    def _extract_pros_cons(cls, genuine_reviews: list[dict]) -> tuple[list[str], list[str]]:
        """Extract key pros and cons from genuine reviews using keyword analysis."""
        pro_keywords = ["满意", "喜欢", "推荐", "好看", "舒服", "不错", "值得", "回购",
                        "面料好", "质量好", "做工好", "性价比", "显瘦", "合适"]
        con_keywords = ["不好", "差", "失望", "垃圾", "不值", "退了", "开线", "掉色",
                        "缩水", "褪色", "起球", "偏大", "偏小", "太薄", "太厚", "不透气"]

        pros = Counter()
        cons = Counter()

        for r in genuine_reviews:
            content = r.get("review_content", "")
            for kw in pro_keywords:
                if kw in content:
                    pros[kw] += 1
            for kw in con_keywords:
                if kw in content:
                    cons[kw] += 1

        return (
            [kw for kw, _ in pros.most_common(5)],
            [kw for kw, _ in cons.most_common(5)],
        )

    # ── Phase 2: LLM deep analysis prompt builder ──────────────

    @classmethod
    def build_llm_prompt(cls, review: ReviewInfo, product_info: ProductInfo) -> str:
        """Build a prompt for LLM-based deep review analysis.

        Only used for reviews that the rule engine can't confidently classify.
        """
        return f"""你是一个电商评论真实性分析专家。请分析以下商品评论是否真实。

## 商品信息
- 名称：{product_info.title}
- 品类：{product_info.category}
- 价格：{product_info.price}元

## 评论内容
- 评分：{review.rating}星
- 内容：{review.content}
- 评论时间：{review.review_date}
- 追评：{review.follow_up_content or '无'}
- 晒图数量：{len(review.images)}
- 买家等级：{review.reviewer_level or '未知'}

## 判断标准
1. 是否有具体的使用细节（尺码、面料、穿着感受）？万能模板评论可疑
2. 文字情感与评分是否一致？
3. 是否有刷单文本特征（过度营销用语、不自然的赞美、过于简短）？
4. 追评是否增加了可信度？

请返回 JSON（不要包含其他文字）：
{{
  "authenticity_score": 0.0-1.0,
  "is_fake": true/false,
  "fake_indicators": ["指标1"],
  "genuine_indicators": ["指标1"],
  "analysis": "一句话分析"
}}"""

    @classmethod
    def compute_temporal_pattern(cls, reviews: list[ReviewInfo]) -> dict:
        """Detect suspicious temporal patterns in reviews."""
        if not reviews:
            return {"is_suspicious": False, "reason": ""}

        dates = [r.review_date for r in reviews if r.review_date]
        if len(dates) < 5:
            return {"is_suspicious": False, "reason": "样本太少"}

        # Check for review bursts (many reviews in a short time)
        dates_sorted = sorted(dates)
        bursts = 0
        for i in range(len(dates_sorted) - 5):
            window = dates_sorted[i:i + 5]
            span = (window[-1] - window[0]).total_seconds()
            if span < 3600:  # 5 reviews within 1 hour
                bursts += 1

        if bursts > 2:
            return {
                "is_suspicious": True,
                "reason": f"检测到{bursts}次评论集中爆发（5条评论/小时内），疑似刷单"
            }

        return {"is_suspicious": False, "reason": "时间分布正常"}
