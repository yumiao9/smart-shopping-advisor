"""AnalysisTask and AnalysisResult models — database-agnostic (SQLite + PG compatible)."""

import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, DateTime, ForeignKey, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base


class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))

    product_url: Mapped[str] = mapped_column(Text)
    platform: Mapped[str] = mapped_column(String(20), nullable=True)

    # Progress tracking
    status: Mapped[str] = mapped_column(String(30), default="QUEUED")
    progress: Mapped[float] = mapped_column(Float, default=0.0)
    current_step: Mapped[str] = mapped_column(String(100), nullable=True)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    celery_task_id: Mapped[str] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    # Relations
    user: Mapped["User"] = relationship(back_populates="analysis_tasks")
    result: Mapped["AnalysisResult"] = relationship(back_populates="task", uselist=False)


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("analysis_tasks.id"), unique=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"))
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"), nullable=True)

    # Verdict
    verdict: Mapped[str] = mapped_column(String(20), nullable=True)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=True)

    # Dimension scores
    dimension_scores: Mapped[str] = mapped_column(JSON, nullable=True)

    summary: Mapped[str] = mapped_column(Text, nullable=True)
    reasoning: Mapped[str] = mapped_column(Text, nullable=True)
    risks: Mapped[str] = mapped_column(JSON, default=list)
    alternatives: Mapped[str] = mapped_column(JSON, nullable=True)

    # Raw analysis data
    review_analysis: Mapped[str] = mapped_column(JSON, nullable=True)
    price_analysis: Mapped[str] = mapped_column(JSON, nullable=True)
    size_recommendation: Mapped[str] = mapped_column(JSON, nullable=True)
    seller_analysis: Mapped[str] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relations
    task: Mapped["AnalysisTask"] = relationship(back_populates="result")
