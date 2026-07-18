"""Pydantic schemas for user API."""

from typing import Optional
from pydantic import BaseModel, Field


class UserProfileInput(BaseModel):
    """User profile input schema."""
    gender: Optional[str] = Field(None, pattern="^(male|female|other)$")
    height_cm: Optional[float] = Field(None, ge=50, le=250, description="身高(cm)")
    weight_kg: Optional[float] = Field(None, ge=20, le=300, description="体重(kg)")
    bust_cm: Optional[float] = Field(None, ge=50, le=200, description="胸围(cm)")
    waist_cm: Optional[float] = Field(None, ge=30, le=200, description="腰围(cm)")
    hip_cm: Optional[float] = Field(None, ge=50, le=200, description="臀围(cm)")
    shoulder_cm: Optional[float] = Field(None, ge=20, le=80, description="肩宽(cm)")
    shoe_size: Optional[float] = Field(None, ge=20, le=50, description="鞋码")
    ring_size: Optional[int] = Field(None, ge=1, le=30, description="戒指圈号")
    wrist_cm: Optional[float] = Field(None, ge=8, le=30, description="手腕围(cm)")
    neck_cm: Optional[float] = Field(None, ge=20, le=60, description="颈围(cm)")
    fit_preference: str = Field("regular", pattern="^(loose|tight|regular)$")
    style_tags: list[str] = Field(default_factory=list)
    budget_range_min: Optional[float] = None
    budget_range_max: Optional[float] = None
    reference_brands: list[dict] = Field(default_factory=list)
    metal_allergy: bool = False
    avoid_materials: list[str] = Field(default_factory=list)


class UserProfileResponse(BaseModel):
    id: str
    user_id: str
    gender: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    bust_cm: Optional[float] = None
    waist_cm: Optional[float] = None
    hip_cm: Optional[float] = None
    shoulder_cm: Optional[float] = None
    shoe_size: Optional[float] = None
    ring_size: Optional[int] = None
    wrist_cm: Optional[float] = None
    neck_cm: Optional[float] = None
    fit_preference: str = "regular"
    style_tags: list[str] = []
    budget_range_min: Optional[float] = None
    budget_range_max: Optional[float] = None
    metal_allergy: bool = False
    avoid_materials: list[str] = []

    class Config:
        from_attributes = True
