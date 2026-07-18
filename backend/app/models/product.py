"""Product, Review, and Seller models — database-agnostic (SQLite + PG compatible)."""

import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Float, Text, DateTime, ForeignKey, Boolean, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base


class Seller(Base):
    __tablename__ = "sellers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    platform: Mapped[str] = mapped_column(String(20))
    platform_seller_id: Mapped[str] = mapped_column(String(100))
    name: Mapped[str] = mapped_column(String(255))
    rating: Mapped[float] = mapped_column(Float, nullable=True)
    description_match: Mapped[float] = mapped_column(Float, nullable=True)
    service_rating: Mapped[float] = mapped_column(Float, nullable=True)
    shipping_rating: Mapped[float] = mapped_column(Float, nullable=True)
    store_age_days: Mapped[int] = mapped_column(Integer, nullable=True)
    crawled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    products: Mapped[list["Product"]] = relationship(back_populates="seller")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    platform: Mapped[str] = mapped_column(String(20))
    platform_product_id: Mapped[str] = mapped_column(String(100))
    url: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text)
    price: Mapped[float] = mapped_column(Float, nullable=True)
    original_price: Mapped[float] = mapped_column(Float, nullable=True)
    main_image_url: Mapped[str] = mapped_column(Text, nullable=True)
    images: Mapped[str] = mapped_column(JSON, default=list)
    category: Mapped[str] = mapped_column(String(100), nullable=True)
    sub_category: Mapped[str] = mapped_column(String(100), nullable=True)
    product_type: Mapped[str] = mapped_column(String(30), default="clothing")
    specs: Mapped[str] = mapped_column(JSON, nullable=True)
    size_chart: Mapped[str] = mapped_column(JSON, nullable=True)
    material: Mapped[str] = mapped_column(String(100), nullable=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=True)
    sales_count: Mapped[int] = mapped_column(Integer, nullable=True)
    monthly_sales: Mapped[int] = mapped_column(Integer, nullable=True)

    seller_id: Mapped[str] = mapped_column(String(36), ForeignKey("sellers.id"), nullable=True)
    crawled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relations
    seller: Mapped["Seller"] = relationship(back_populates="products")
    reviews: Mapped[list["Review"]] = relationship(back_populates="product")
    price_history: Mapped[list["PriceHistory"]] = relationship(back_populates="product")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"))

    rating: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text, default="")
    images: Mapped[str] = mapped_column(JSON, default=list)
    is_follow_up: Mapped[bool] = mapped_column(Boolean, default=False)
    follow_up_content: Mapped[str] = mapped_column(Text, nullable=True)
    follow_up_days: Mapped[int] = mapped_column(Integer, nullable=True)

    reviewer_name: Mapped[str] = mapped_column(String(100), default="")
    reviewer_level: Mapped[str] = mapped_column(String(50), nullable=True)
    is_anonymous: Mapped[bool] = mapped_column(Boolean, default=False)

    review_date: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    helpful_count: Mapped[int] = mapped_column(Integer, default=0)
    sku_info: Mapped[str] = mapped_column(String(200), nullable=True)

    # Analysis results
    authenticity_score: Mapped[float] = mapped_column(Float, nullable=True)
    authenticity_analysis: Mapped[str] = mapped_column(JSON, nullable=True)
    is_fake: Mapped[bool] = mapped_column(Boolean, nullable=True)

    crawled_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relations
    product: Mapped["Product"] = relationship(back_populates="reviews")


class PriceHistory(Base):
    __tablename__ = "price_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_id: Mapped[str] = mapped_column(String(36), ForeignKey("products.id"))

    price: Mapped[float] = mapped_column(Float)
    platform: Mapped[str] = mapped_column(String(20))
    recorded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relations
    product: Mapped["Product"] = relationship(back_populates="price_history")
