"""
Usage tracking model - Track token and cost usage per tenant.
"""

import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import Integer, String, DateTime, ForeignKey, Float, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


class UsageLog(Base):
    """
    Usage log for tracking AI token consumption and costs.

    Used for:
    - Billing and quota enforcement
    - Usage analytics per tenant
    - Cost optimization insights
    """

    __tablename__ = "usage_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # Link to tenant
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # What action triggered this usage
    action_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )  # e.g., "post_generation", "keyword_research", "seo_optimization"

    # Token usage
    input_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    output_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0
    )
    total_tokens: Mapped[int] = mapped_column(
        Integer,
        default=0
    )

    # Cost estimation
    estimated_cost: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True
    )  # In USD

    # AI Provider info
    ai_provider: Mapped[str] = mapped_column(
        String(50),
        default="claude"
    )
    ai_model: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )

    # Related entities
    schedule_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )
    post_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        nullable=True
    )

    # Additional metadata
    metadata: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        default=dict
    )

    # Timestamp
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        index=True
    )

    # Relationships
    tenant = relationship("Tenant", back_populates="usage_logs")

    def __repr__(self):
        return f"<UsageLog {self.action_type} - {self.total_tokens} tokens>"
