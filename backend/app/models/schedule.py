"""
Schedule model - Automatic post scheduling configuration.
Defines when and how blog posts should be automatically generated.
"""

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, List
from sqlalchemy import Boolean, String, DateTime, Integer, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


class ScheduleInterval(str, Enum):
    """Available scheduling intervals."""
    HOURLY = "hourly"            # Every hour (for testing)
    DAILY = "daily"              # Every day
    EVERY_3_DAYS = "every_3_days"  # Every 3 days
    WEEKLY = "weekly"            # Once a week (Monday)
    BIWEEKLY = "biweekly"        # Every 2 weeks
    MONTHLY = "monthly"          # Once a month


# Mapping intervals to cron expressions
INTERVAL_CRON_MAP = {
    ScheduleInterval.HOURLY: "0 * * * *",              # Every hour
    ScheduleInterval.DAILY: "0 {hour} * * *",          # Daily at specified hour
    ScheduleInterval.EVERY_3_DAYS: "0 {hour} */3 * *", # Every 3 days
    ScheduleInterval.WEEKLY: "0 {hour} * * 1",         # Every Monday
    ScheduleInterval.BIWEEKLY: "0 {hour} 1,15 * *",    # 1st and 15th of month
    ScheduleInterval.MONTHLY: "0 {hour} 1 * *",        # 1st of month
}


class PostLength(str, Enum):
    """Target post length options."""
    SHORT = "short"          # 500-700 words
    MEDIUM = "medium"        # 1000-1500 words
    LONG = "long"            # 2000-3000 words
    VERY_LONG = "very_long"  # 3000-5000 words


class Schedule(Base):
    """
    Automatic post scheduling configuration.

    Defines:
    - When to generate posts (interval, hour, timezone)
    - What content to generate (keywords, topics, length)
    - Quality gates (min SEO score for auto-publish)
    - Statistics tracking
    """

    __tablename__ = "schedules"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Link to tenant (multi-tenant support)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Schedule identification
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )

    # Timing configuration
    interval: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ScheduleInterval.WEEKLY.value
    )
    publish_hour: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10  # 10:00 UTC
    )
    timezone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="UTC"
    )

    # Custom cron (overrides interval if set)
    custom_cron: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )

    # Content configuration
    target_keywords: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String),
        nullable=True,
        default=list
    )
    exclude_keywords: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String),
        nullable=True,
        default=list
    )
    topics: Mapped[Optional[List[str]]] = mapped_column(
        ARRAY(String),
        nullable=True,
        default=list
    )  # Predefined topics to choose from

    post_length: Mapped[str] = mapped_column(
        String(50),
        default=PostLength.LONG.value
    )
    language: Mapped[str] = mapped_column(
        String(10),
        default="en"
    )
    tone: Mapped[str] = mapped_column(
        String(50),
        default="professional"
    )

    # Publication settings
    auto_publish: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )  # True = publish immediately, False = save as draft

    min_seo_score: Mapped[int] = mapped_column(
        Integer,
        default=30
    )  # Minimum SEO score for auto-publish

    # Additional prompt context
    additional_context: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )  # Extra instructions for AI

    # Output configuration (JSON for flexibility)
    output_config: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        default=dict
    )  # webhook_url, headers, etc.

    # Status
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True
    )

    # Tracking
    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )
    next_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True
    )

    # Statistics
    total_posts_generated: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    successful_posts: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    failed_posts: Mapped[int] = mapped_column(
        Integer,
        default=0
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
    tenant = relationship("Tenant", back_populates="schedules")
    posts = relationship("Post", back_populates="schedule", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Schedule {self.name} ({self.interval})>"

    def get_cron_expression(self) -> str:
        """Generate cron expression based on interval and publish hour."""
        if self.custom_cron:
            return self.custom_cron

        template = INTERVAL_CRON_MAP.get(
            ScheduleInterval(self.interval),
            INTERVAL_CRON_MAP[ScheduleInterval.WEEKLY]
        )
        return template.format(hour=self.publish_hour)

    def get_interval_display(self) -> str:
        """Human-readable interval description."""
        displays = {
            ScheduleInterval.HOURLY.value: "Every hour",
            ScheduleInterval.DAILY.value: "Daily",
            ScheduleInterval.EVERY_3_DAYS.value: "Every 3 days",
            ScheduleInterval.WEEKLY.value: "Weekly",
            ScheduleInterval.BIWEEKLY.value: "Bi-weekly",
            ScheduleInterval.MONTHLY.value: "Monthly",
        }
        return displays.get(self.interval, self.interval)

    def get_word_count_target(self) -> tuple[int, int]:
        """Get target word count range based on post_length setting."""
        targets = {
            PostLength.SHORT.value: (500, 700),
            PostLength.MEDIUM.value: (1000, 1500),
            PostLength.LONG.value: (2000, 3000),
            PostLength.VERY_LONG.value: (3000, 5000),
        }
        return targets.get(self.post_length, (1000, 1500))

    def get_success_rate(self) -> float:
        """Calculate success rate percentage."""
        if self.total_posts_generated == 0:
            return 0.0
        return (self.successful_posts / self.total_posts_generated) * 100
