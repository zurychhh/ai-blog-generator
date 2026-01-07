"""
Tenant model - Multi-tenant support for the SaaS platform.
Each tenant can have their own AI configuration, limits, and schedules.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Boolean, String, DateTime, Integer, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


class Tenant(Base):
    """
    Tenant represents a customer account in the multi-tenant SaaS.

    Each tenant has:
    - Their own AI provider configuration (Claude or OpenAI)
    - Usage limits and tracking
    - Multiple schedules for automated blog generation
    """

    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Basic info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # AI Configuration
    ai_provider: Mapped[str] = mapped_column(
        String(50),
        default="claude",
        nullable=False
    )  # "claude" or "openai"

    ai_api_key_encrypted: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )  # Encrypted API key storage

    ai_model: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )  # Override default model

    # Monthly limits
    monthly_token_limit: Mapped[int] = mapped_column(
        Integer,
        default=1000000
    )
    monthly_post_limit: Mapped[int] = mapped_column(
        Integer,
        default=100
    )

    # Current month usage (reset monthly)
    tokens_used_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    posts_generated_this_month: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    usage_reset_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )

    # Content settings
    default_language: Mapped[str] = mapped_column(
        String(10),
        default="en"
    )
    default_tone: Mapped[str] = mapped_column(
        String(50),
        default="professional"
    )

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    # Webhook for post delivery (optional)
    webhook_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    webhook_secret: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )

    # Timestamps
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    # Relationships
    schedules = relationship("Schedule", back_populates="tenant", cascade="all, delete-orphan")
    posts = relationship("Post", back_populates="tenant", cascade="all, delete-orphan")
    usage_logs = relationship("UsageLog", back_populates="tenant", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Tenant {self.name} ({self.slug})>"

    def has_tokens_available(self, needed: int = 0) -> bool:
        """Check if tenant has tokens available."""
        return self.tokens_used_this_month + needed <= self.monthly_token_limit

    def has_posts_available(self, needed: int = 1) -> bool:
        """Check if tenant can generate more posts."""
        return self.posts_generated_this_month + needed <= self.monthly_post_limit

    def get_remaining_tokens(self) -> int:
        """Get remaining tokens for current month."""
        return max(0, self.monthly_token_limit - self.tokens_used_this_month)

    def get_remaining_posts(self) -> int:
        """Get remaining posts for current month."""
        return max(0, self.monthly_post_limit - self.posts_generated_this_month)
