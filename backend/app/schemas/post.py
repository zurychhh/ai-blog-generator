"""
Pydantic schemas for Post API endpoints.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field


class PostStatus(str, Enum):
    """Post status options."""
    DRAFT = "draft"
    PUBLISHED = "published"
    SCHEDULED = "scheduled"
    FAILED = "failed"


class PostCreate(BaseModel):
    """Schema for creating a new post (manual creation)."""

    title: str = Field(..., min_length=1, max_length=500)
    content: str = Field(..., min_length=1)
    slug: Optional[str] = Field(None, max_length=500)

    meta_title: Optional[str] = Field(None, max_length=70)
    meta_description: Optional[str] = Field(None, max_length=160)
    keywords: List[str] = Field(default_factory=list)

    status: PostStatus = PostStatus.DRAFT
    scheduled_at: Optional[datetime] = None


class PostUpdate(BaseModel):
    """Schema for updating an existing post."""

    title: Optional[str] = Field(None, min_length=1, max_length=500)
    content: Optional[str] = Field(None, min_length=1)
    slug: Optional[str] = Field(None, max_length=500)

    meta_title: Optional[str] = Field(None, max_length=70)
    meta_description: Optional[str] = Field(None, max_length=160)
    keywords: Optional[List[str]] = None

    status: Optional[PostStatus] = None
    scheduled_at: Optional[datetime] = None


class PostResponse(BaseModel):
    """Schema for post response."""

    id: UUID
    tenant_id: UUID
    schedule_id: Optional[UUID] = None

    # Content
    title: str
    slug: Optional[str] = None
    content: str
    excerpt: Optional[str] = None

    # SEO
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None
    keywords: List[str]
    seo_score: Optional[int] = None

    # Quality metrics
    readability_score: Optional[float] = None
    keyword_density: Optional[Dict[str, float]] = None
    word_count: Optional[int] = None

    # Workflow
    status: str
    scheduled_at: Optional[datetime] = None
    published_at: Optional[datetime] = None
    published_url: Optional[str] = None

    # AI metadata
    tokens_used: int
    ai_model: Optional[str] = None
    generation_cost: Optional[float] = None

    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PostListResponse(BaseModel):
    """Schema for list of posts."""

    items: List[PostResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class PostGenerateRequest(BaseModel):
    """Schema for manual post generation request."""

    topic: str = Field(..., min_length=1, max_length=500)
    keyword: Optional[str] = Field(None, max_length=100)
    length: str = Field(default="long", pattern="^(short|medium|long|very_long)$")
    language: str = Field(default="en", max_length=10)
    tone: str = Field(default="professional", max_length=50)
    additional_context: Optional[str] = None
    auto_publish: bool = False


class PostGenerateResponse(BaseModel):
    """Schema for post generation response."""

    success: bool
    post_id: Optional[str] = None
    title: Optional[str] = None
    status: Optional[str] = None
    seo_score: Optional[int] = None
    word_count: Optional[int] = None
    tokens_used: Optional[int] = None
    error: Optional[str] = None
