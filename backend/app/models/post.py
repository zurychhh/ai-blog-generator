"""
Post model - Generated blog posts with SEO metadata.
"""

import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import Integer, String, DateTime, Text, ForeignKey, Float
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


class PostStatus:
    """Post status constants."""
    DRAFT = "draft"
    PUBLISHED = "published"
    SCHEDULED = "scheduled"
    FAILED = "failed"


class Post(Base):
    """
    Blog post with full SEO metadata.

    Contains:
    - Generated content (HTML)
    - SEO metadata (title, description, keywords)
    - Quality metrics (readability, keyword density, SEO score)
    - AI usage tracking (tokens, model used)
    """

    __tablename__ = "posts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Link to tenant and schedule
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    schedule_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("schedules.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Content
    title: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )
    slug: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        index=True
    )
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )  # HTML content
    excerpt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # SEO Metadata
    meta_title: Mapped[Optional[str]] = mapped_column(
        String(70),
        nullable=True
    )  # Max 60-70 chars
    meta_description: Mapped[Optional[str]] = mapped_column(
        String(160),
        nullable=True
    )  # Max 160 chars
    keywords: Mapped[List] = mapped_column(
        JSONB,
        default=list
    )  # List of keywords
    canonical_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # SEO Score (0-100)
    seo_score: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )

    # Quality Metrics
    readability_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True
    )  # Flesch Reading Ease
    keyword_density: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True
    )  # Keyword -> density %
    word_count: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )

    # Workflow
    status: Mapped[str] = mapped_column(
        String(50),
        default=PostStatus.DRAFT,
        index=True
    )
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )
    published_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )
    published_url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )  # URL after publishing to external platform

    # AI Metadata
    source_urls: Mapped[List] = mapped_column(
        JSONB,
        default=list
    )  # List of source URLs used
    tokens_used: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    ai_model: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    generation_cost: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True
    )  # Estimated cost in USD

    # Generation context (for debugging/reproducibility)
    generation_prompt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )  # Prompt used (truncated)
    topic_source: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True
    )  # Where the topic came from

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
    tenant = relationship("Tenant", back_populates="posts")
    schedule = relationship("Schedule", back_populates="posts")

    def __repr__(self):
        return f"<Post '{self.title[:30]}...' ({self.status})>"

    def is_published(self) -> bool:
        """Check if post is published."""
        return self.status == PostStatus.PUBLISHED

    def is_draft(self) -> bool:
        """Check if post is draft."""
        return self.status == PostStatus.DRAFT

    def is_scheduled(self) -> bool:
        """Check if post is scheduled."""
        return self.status == PostStatus.SCHEDULED

    def to_api_response(self) -> dict:
        """Convert to API response format."""
        return {
            "id": str(self.id),
            "title": self.title,
            "slug": self.slug,
            "content": self.content,
            "excerpt": self.excerpt,
            "meta_title": self.meta_title,
            "meta_description": self.meta_description,
            "keywords": self.keywords,
            "seo_score": self.seo_score,
            "word_count": self.word_count,
            "readability_score": self.readability_score,
            "status": self.status,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "published_url": self.published_url,
            "created_at": self.created_at.isoformat(),
        }
