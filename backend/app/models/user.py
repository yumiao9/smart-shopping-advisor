"""User and UserProfile models — database-agnostic (SQLite + PG compatible)."""

import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=True)
    nickname: Mapped[str] = mapped_column(String(100), default="用户")
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    profile: Mapped["UserProfile"] = relationship(back_populates="user", uselist=False)
    analysis_tasks: Mapped[list["AnalysisTask"]] = relationship(back_populates="user")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), unique=True)

    # Body measurements
    gender: Mapped[str] = mapped_column(String(10), nullable=True)
    height_cm: Mapped[float] = mapped_column(Float, nullable=True)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=True)
    bust_cm: Mapped[float] = mapped_column(Float, nullable=True)
    waist_cm: Mapped[float] = mapped_column(Float, nullable=True)
    hip_cm: Mapped[float] = mapped_column(Float, nullable=True)
    shoulder_cm: Mapped[float] = mapped_column(Float, nullable=True)
    shoe_size: Mapped[float] = mapped_column(Float, nullable=True)
    ring_size: Mapped[int] = mapped_column(Integer, nullable=True)
    wrist_cm: Mapped[float] = mapped_column(Float, nullable=True)
    neck_cm: Mapped[float] = mapped_column(Float, nullable=True)

    # Preferences
    fit_preference: Mapped[str] = mapped_column(String(20), default="regular")
    style_tags: Mapped[str] = mapped_column(JSON, default=list)
    budget_range_min: Mapped[float] = mapped_column(Float, nullable=True)
    budget_range_max: Mapped[float] = mapped_column(Float, nullable=True)
    reference_brands: Mapped[str] = mapped_column(JSON, default=list)

    # Restrictions
    metal_allergy: Mapped[bool] = mapped_column(Boolean, default=False)
    avoid_materials: Mapped[str] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    user: Mapped["User"] = relationship(back_populates="profile")
