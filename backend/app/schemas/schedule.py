"""
Pydantic schemas for Schedule API endpoints.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field


class ScheduleInterval(str, Enum):
    """Available scheduling intervals."""
    HOURLY = "hourly"
    DAILY = "daily"
    EVERY_3_DAYS = "every_3_days"
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    MONTHLY = "monthly"


class PostLength(str, Enum):
    """Target post length options."""
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"
    VERY_LONG = "very_long"


class ScheduleCreate(BaseModel):
    """Schema for creating a new schedule."""

    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None

    # Timing
    interval: ScheduleInterval = ScheduleInterval.WEEKLY
    publish_hour: int = Field(default=10, ge=0, le=23)
    timezone: str = "UTC"
    custom_cron: Optional[str] = None

    # Content
    target_keywords: Optional[List[str]] = Field(default_factory=list)
    exclude_keywords: Optional[List[str]] = Field(default_factory=list)
    topics: Optional[List[str]] = Field(default_factory=list)
    post_length: PostLength = PostLength.LONG
    language: str = "en"
    tone: str = "professional"

    # Publication
    auto_publish: bool = True
    min_seo_score: int = Field(default=30, ge=0, le=100)

    # Additional
    additional_context: Optional[str] = None
    is_active: bool = True


class ScheduleUpdate(BaseModel):
    """Schema for updating an existing schedule."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None

    interval: Optional[ScheduleInterval] = None
    publish_hour: Optional[int] = Field(None, ge=0, le=23)
    timezone: Optional[str] = None
    custom_cron: Optional[str] = None

    target_keywords: Optional[List[str]] = None
    exclude_keywords: Optional[List[str]] = None
    topics: Optional[List[str]] = None
    post_length: Optional[PostLength] = None
    language: Optional[str] = None
    tone: Optional[str] = None

    auto_publish: Optional[bool] = None
    min_seo_score: Optional[int] = Field(None, ge=0, le=100)

    additional_context: Optional[str] = None
    is_active: Optional[bool] = None


class ScheduleResponse(BaseModel):
    """Schema for schedule response."""

    id: UUID
    tenant_id: UUID
    name: str
    description: Optional[str] = None

    # Timing
    interval: str
    interval_display: str
    publish_hour: int
    timezone: str
    cron_expression: str

    # Content
    target_keywords: List[str]
    exclude_keywords: List[str]
    topics: List[str]
    post_length: str
    language: str
    tone: str

    # Publication
    auto_publish: bool
    min_seo_score: int

    # Status
    is_active: bool
    last_run_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None

    # Statistics
    total_posts_generated: int
    successful_posts: int
    failed_posts: int
    success_rate: float

    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScheduleListResponse(BaseModel):
    """Schema for list of schedules."""

    items: List[ScheduleResponse]
    total: int


class ScheduleRunResponse(BaseModel):
    """Schema for schedule run response."""

    success: bool
    message: str
    task_id: Optional[str] = None
    post_id: Optional[str] = None
    seo_score: Optional[int] = None


class ScheduleStats(BaseModel):
    """Schema for schedule statistics."""

    total_schedules: int
    active_schedules: int
    total_posts_generated: int
    successful_posts: int
    failed_posts: int
    success_rate: float
    posts_last_7_days: int
    posts_last_30_days: int
    upcoming_posts: List[dict]
