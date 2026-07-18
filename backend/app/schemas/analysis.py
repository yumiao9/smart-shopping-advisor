"""Pydantic schemas for analysis API."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """Request to start a product analysis."""
    product_url: str = Field(..., description="商品链接", min_length=5)
    user_id: Optional[str] = Field(None, description="用户ID")
    user_profile: Optional["UserProfileInput"] = Field(None, description="内联用户画像")
    extracted_data: Optional[dict] = Field(None, description="浏览器插件预提取数据")


class AnalyzeResponse(BaseModel):
    """Response after submitting an analysis task."""
    task_id: str
    status: str
    message: str


class TaskStatusResponse(BaseModel):
    """Analysis task status."""
    task_id: str
    status: str
    progress: float
    current_step: Optional[str] = None
    product_url: str
    platform: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


class DimensionScores(BaseModel):
    review_quality: int = Field(0, ge=0, le=100)
    price_value: int = Field(0, ge=0, le=100)
    size_match: int = Field(0, ge=0, le=100)
    seller_trust: int = Field(0, ge=0, le=100)
    aesthetic_match: int = Field(0, ge=0, le=100)


class ReviewAnalysisResult(BaseModel):
    overall_score: float
    total_reviews: int
    fake_count: int
    fake_ratio: float
    genuine_ratio: float
    weighted_avg_rating: float
    raw_avg_rating: float
    pros: list[str] = []
    cons: list[str] = []


class PriceAnalysisResult(BaseModel):
    price_score: float
    is_good_deal: bool
    current_price: Optional[float] = None
    original_price: Optional[float] = None
    discount_rate: Optional[float] = None
    assessment: str
    cross_platform: list[dict] = []
    price_history_summary: Optional[dict] = None


class SizeRecommendationResult(BaseModel):
    recommended_size: Optional[str] = None
    confidence: float
    reasoning: str
    sizing_bias: Optional[str] = None
    method: str
    warnings: list[str] = []


class AnalysisResultResponse(BaseModel):
    """Complete analysis result."""
    task_id: str
    status: str
    product_title: Optional[str] = None
    product_url: Optional[str] = None
    platform: Optional[str] = None
    product_type: Optional[str] = None
    verdict: Optional[str] = None
    overall_score: Optional[int] = None
    scores: Optional[DimensionScores] = None
    summary: Optional[str] = None
    reasoning: Optional[str] = None
    risks: list[str] = []
    review_analysis: Optional[ReviewAnalysisResult] = None
    price_analysis: Optional[PriceAnalysisResult] = None
    size_recommendation: Optional[SizeRecommendationResult] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None


from app.schemas.user import UserProfileInput  # noqa: E402
AnalyzeRequest.model_rebuild()
