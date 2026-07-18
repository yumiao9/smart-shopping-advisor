"""Final recommendation engine powered by LLM (Claude API).

Aggregates all analysis dimensions into a structured purchase recommendation:
- BUY / CONSIDER / SKIP verdict
- Dimension scores (review quality, price value, size match, seller trust, aesthetic)
- Reasoning, risks, and alternatives
"""

import json
from typing import Optional

from loguru import logger

from app.config import get_settings


class RecommendationEngine:
    """LLM-powered recommendation aggregator."""

    # ── Prompt templates ──────────────────────────────────────

    SYSTEM_PROMPT = """你是消费者的私人购物顾问"智购助手"。你的任务是基于多维度的商品分析数据，给出专业的购买建议。

## 输出规则
1. 综合所有维度给出 verdict: "BUY"（推荐购买）、"CONSIDER"（可以考虑）或 "SKIP"（不建议购买）
2. 每个维度打分 0-100
3. 给出具体、有依据的 reasoning，提到关键数据点
4. 诚实指出风险和缺点，不要一味说好话
5. 如果用户体型与商品不匹配，要明确提醒
6. 对于饰品，特别关注材质真实性和过敏风险

## 打分标准
- review_quality: 评论可信度，假评论越多分越低
- price_value: 性价比，价格越合理分越高
- size_match: 尺码匹配度，越合适分越高
- seller_trust: 店铺信誉，评分越高分越高
- aesthetic_match: 风格匹配度，与用户偏好越接近分越高

只返回 JSON，不要包含其他文字。"""

    USER_PROMPT_TEMPLATE = """## 商品信息
- 名称：{product_title}
- 品类：{category} / {sub_category}
- 商品类型：{product_type}
- 当前价格：{price}元
- 原价：{original_price}元
- 平台：{platform}
- 材质：{material}
- 品牌：{brand}
- 月销量：{monthly_sales}

## 用户画像
- 性别：{gender}
- 身高：{height}cm / 体重：{weight}kg
- 三围：胸{bust}cm / 腰{waist}cm / 臀{hip}cm
- 肩宽：{shoulder}cm
- 风格偏好：{style_tags}
- 穿着偏好：{fit_preference}
- 预算范围：{budget_range}
- 金属过敏：{metal_allergy}

## 评论分析
- 评论可信度：{review_score}/100
- 总评论数：{total_reviews}条
- 疑似假评论占比：{fake_ratio}%
- 真实评论好评率：{genuine_positive_ratio}%
- 加权平均评分：{weighted_rating}/5
- 关键优点：{pros}
- 关键缺点：{cons}

## 价格分析
- 价格评分：{price_score}/100
- 是否好价：{is_good_deal}
- 价格评价：{price_assessment}
- 跨平台数据：{cross_platform_info}

## 尺码分析
- 推荐尺码：{recommended_size}
- 匹配置信度：{size_confidence}%
- 尺码建议：{size_reasoning}
- 尺码偏差：{sizing_bias}
- 注意事项：{size_warnings}

## 店铺信息
- 店铺名称：{seller_name}
- 店铺评分：{seller_rating}
- 描述相符度：{description_match}

请基于以上信息，给出购买建议（JSON 格式）。"""

    def __init__(self):
        self.settings = get_settings()

    # ── Rule-based fallback (no LLM required) ─────────────────

    def recommend_by_rules(self, analysis_data: dict) -> dict:
        """Fast rule-based recommendation when LLM is unavailable."""
        try:
            return self._recommend_by_rules_impl(analysis_data)
        except Exception as e:
            logger.error(f"recommend_by_rules failed: {e}", exc_info=True)
            return {
                "verdict": "CONSIDER",
                "overall_score": 50,
                "scores": {"review_quality": 50, "price_value": 50, "size_match": 50,
                           "seller_trust": 50, "aesthetic_match": 50},
                "summary": "系统分析遇到问题，建议自行判断",
                "reasoning": f"分析引擎异常: {e}",
                "risks": ["分析过程中出现技术问题，结果仅供参考"],
                "alternatives": None,
            }

    def _recommend_by_rules_impl(self, analysis_data: dict) -> dict:
        """Implementation of rule-based recommendation."""
        scores = {}
        safe_int = lambda v, d=50: int(v) if isinstance(v, (int, float)) and v is not None else d

        # Review quality score
        review_data = (analysis_data.get("review_analysis") or {})
        scores["review_quality"] = safe_int(review_data.get("overall_score"))

        # Price value score
        price_data = (analysis_data.get("price_analysis") or {})
        scores["price_value"] = safe_int(price_data.get("price_score"))

        # Size match score
        size_data = (analysis_data.get("size_recommendation") or {})
        scores["size_match"] = safe_int(size_data.get("confidence"))

        # Seller trust score
        seller_data = (analysis_data.get("seller_analysis") or {})
        seller_rating = seller_data.get("rating") if seller_data else None
        if not isinstance(seller_rating, (int, float)) or seller_rating is None:
            seller_rating = 4.5
        scores["seller_trust"] = int(min(seller_rating / 5.0 * 100, 100))

        # Aesthetic match (default when no style data)
        scores["aesthetic_match"] = 60

        # Weighted overall
        weights = {"review_quality": 0.30, "price_value": 0.25, "size_match": 0.25,
                   "seller_trust": 0.10, "aesthetic_match": 0.10}
        overall = sum(scores[k] * weights[k] for k in weights)

        # Verdict
        if overall >= 75:
            verdict = "BUY"
        elif overall >= 50:
            verdict = "CONSIDER"
        else:
            verdict = "SKIP"

        # Collect risks
        risks = []
        if scores["review_quality"] < 50:
            risks.append("评论可信度较低，存在较多疑似刷单评论")
        if scores["price_value"] < 50:
            risks.append("当前价格偏高，性价比一般")
        if scores["size_match"] < 50:
            risks.append("尺码匹配度较低，退换风险较大")
        if scores["seller_trust"] < 40:
            risks.append("店铺信誉偏低，请谨慎购买")

        return {
            "verdict": verdict,
            "overall_score": int(overall),
            "scores": scores,
            "summary": self._generate_summary(verdict, overall),
            "reasoning": self._generate_reasoning(verdict, scores, analysis_data),
            "risks": risks,
            "alternatives": None,
        }

    def _generate_summary(self, verdict: str, score: int) -> str:
        summaries = {
            "BUY": f"综合评分{score}分，推荐购买。各方面表现不错，可以入手。",
            "CONSIDER": f"综合评分{score}分，可以购买但有些方面需要注意。建议仔细考虑后再决定。",
            "SKIP": f"综合评分{score}分，不太推荐购买。存在较多问题，建议寻找替代品。",
        }
        return summaries.get(verdict, f"综合评分{score}分")

    def _generate_reasoning(self, verdict: str, scores: dict, data: dict) -> str:
        parts = []

        review_score = scores.get("review_quality", 0)
        if review_score >= 70:
            parts.append("评论可信度较高，买家反馈真实")
        elif review_score < 40:
            parts.append("评论疑似刷单较多，需谨慎对待好评")

        price_score = scores.get("price_value", 0)
        price_data = data.get("price_analysis", {})
        if price_score >= 70:
            parts.append(f"当前价格{price_data.get('current_price', '?')}元，性价比较好")
        elif price_score < 40:
            parts.append("价格偏高，不建议现在入手")

        size_score = scores.get("size_match", 0)
        size_data = data.get("size_recommendation", {})
        rec_size = size_data.get("recommended_size", "")
        if rec_size and size_score >= 60:
            parts.append(f"尺码匹配度较好，推荐选择{rec_size}码")
        elif size_score < 30:
            parts.append("尺码信息不足，可能存在尺码风险")

        return "；".join(parts) if parts else "数据不足以给出详细分析"

    # ── LLM-based recommendation ──────────────────────────────

    def build_recommendation_prompt(self, analysis_data: dict) -> str:
        """Build the complete prompt for LLM recommendation."""
        product = analysis_data.get("product", {})
        user = analysis_data.get("user_profile", {})
        review = analysis_data.get("review_analysis", {})
        price = analysis_data.get("price_analysis", {})
        size = analysis_data.get("size_recommendation", {})
        seller = analysis_data.get("seller_analysis", {})

        # Format cross-platform info
        cross = price.get("cross_platform", [])
        cross_info = "暂无"
        if cross:
            cross_info = "; ".join(
                f"{p.get('platform', '?')}: {p.get('price', '?')}元" for p in cross
            )

        # Format budget
        budget_min = user.get("budget_range_min", "")
        budget_max = user.get("budget_range_max", "")
        budget_range = f"{budget_min}-{budget_max}元" if budget_min and budget_max else "未设置"

        return self.USER_PROMPT_TEMPLATE.format(
            product_title=product.get("title", "未知"),
            category=product.get("category", "未知"),
            sub_category=product.get("sub_category", ""),
            product_type=product.get("product_type", "clothing"),
            price=product.get("price", "?"),
            original_price=product.get("original_price", "?"),
            platform=product.get("platform", "?"),
            material=product.get("material", "未知"),
            brand=product.get("brand", "未知"),
            monthly_sales=product.get("monthly_sales", "?"),

            gender=user.get("gender", "未设置"),
            height=user.get("height_cm", "?"),
            weight=user.get("weight_kg", "?"),
            bust=user.get("bust_cm", "?"),
            waist=user.get("waist_cm", "?"),
            hip=user.get("hip_cm", "?"),
            shoulder=user.get("shoulder_cm", "?"),
            style_tags=", ".join(user.get("style_tags", [])) or "未设置",
            fit_preference=user.get("fit_preference", "regular"),
            budget_range=budget_range,
            metal_allergy="是（请注意材质）" if user.get("metal_allergy") else "否",

            review_score=review.get("overall_score", "?"),
            total_reviews=review.get("total_reviews", "?"),
            fake_ratio=review.get("fake_ratio", "?"),
            genuine_positive_ratio=review.get("genuine_ratio", "?"),
            weighted_rating=review.get("weighted_avg_rating", "?"),
            pros=", ".join(review.get("pros", [])) or "暂无",
            cons=", ".join(review.get("cons", [])) or "暂无",

            price_score=price.get("price_score", "?"),
            is_good_deal="是" if price.get("is_good_deal") else "否",
            price_assessment=price.get("assessment", ""),
            cross_platform_info=cross_info,

            recommended_size=size.get("recommended_size", "未知"),
            size_confidence=size.get("confidence", "?"),
            size_reasoning=size.get("reasoning", ""),
            sizing_bias=size.get("sizing_bias", "?"),
            size_warnings="; ".join(size.get("warnings", [])) or "无",

            seller_name=seller.get("name", "未知"),
            seller_rating=seller.get("rating", "?"),
            description_match=seller.get("description_match", "?"),
        )

    async def recommend_llm(self, analysis_data: dict) -> dict:
        """Call Claude API for recommendation. Falls back to rules on error."""
        try:
            from anthropic import AsyncAnthropic

            if not self.settings.ANTHROPIC_API_KEY:
                logger.warning("No Anthropic API key configured, using rule-based recommendation")
                return self.recommend_by_rules(analysis_data)

            client = AsyncAnthropic(api_key=self.settings.ANTHROPIC_API_KEY)
            user_prompt = self.build_recommendation_prompt(analysis_data)

            response = await client.messages.create(
                model=self.settings.CLAUDE_MODEL,
                max_tokens=self.settings.CLAUDE_MAX_TOKENS,
                system=self.SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_prompt}],
            )

            # Parse JSON from response
            content = response.content[0].text if response.content else ""
            result = self._parse_llm_response(content)

            logger.info(f"LLM recommendation: verdict={result.get('verdict')}, "
                        f"score={result.get('overall_score')}")
            return result

        except Exception as e:
            logger.error(f"LLM recommendation failed: {e}, falling back to rules")
            return self.recommend_by_rules(analysis_data)

    def _parse_llm_response(self, text: str) -> dict:
        """Parse JSON from LLM response, handling markdown code blocks."""
        text = text.strip()

        # Remove markdown code fences if present
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            # Try to extract JSON object
            import re
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
            logger.error(f"Failed to parse LLM response: {text[:200]}")
            return {"verdict": "CONSIDER", "overall_score": 50,
                    "summary": "AI 分析异常，请稍后重试", "error": "parse_failed"}

    # ── Unified entry point ───────────────────────────────────

    async def recommend(self, analysis_data: dict, use_llm: bool = True) -> dict:
        """Main recommendation entry point.

        Args:
            analysis_data: {product, user_profile, review_analysis,
                           price_analysis, size_recommendation, seller_analysis}
            use_llm: if False, use rule-based only
        """
        if use_llm and self.settings.ANTHROPIC_API_KEY:
            return await self.recommend_llm(analysis_data)
        else:
            return self.recommend_by_rules(analysis_data)
