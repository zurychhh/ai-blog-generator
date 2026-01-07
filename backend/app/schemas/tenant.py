"""
Pydantic schemas for Tenant API endpoints.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, EmailStr


class AIProvider(str, Enum):
    """Available AI providers."""
    CLAUDE = "claude"
    OPENAI = "openai"


class TenantCreate(BaseModel):
    """Schema for creating a new tenant."""

    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    email: Optional[EmailStr] = None

    # AI Configuration
    ai_provider: AIProvider = AIProvider.CLAUDE
    ai_api_key: Optional[str] = None  # Will be encrypted
    ai_model: Optional[str] = None

    # Limits
    monthly_token_limit: int = Field(default=1000000, ge=0)
    monthly_post_limit: int = Field(default=100, ge=0)

    # Content settings
    default_language: str = "en"
    default_tone: str = "professional"

    # Webhook (optional)
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None


class TenantUpdate(BaseModel):
    """Schema for updating an existing tenant."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    email: Optional[EmailStr] = None

    ai_provider: Optional[AIProvider] = None
    ai_api_key: Optional[str] = None
    ai_model: Optional[str] = None

    monthly_token_limit: Optional[int] = Field(None, ge=0)
    monthly_post_limit: Optional[int] = Field(None, ge=0)

    default_language: Optional[str] = None
    default_tone: Optional[str] = None

    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None

    is_active: Optional[bool] = None


class TenantResponse(BaseModel):
    """Schema for tenant response."""

    id: UUID
    name: str
    slug: str
    email: Optional[str] = None

    # AI Configuration (without API key)
    ai_provider: str
    ai_model: Optional[str] = None
    has_api_key: bool  # Indicates if API key is configured

    # Limits
    monthly_token_limit: int
    monthly_post_limit: int

    # Current usage
    tokens_used_this_month: int
    posts_generated_this_month: int
    tokens_remaining: int
    posts_remaining: int

    # Content settings
    default_language: str
    default_tone: str

    # Webhook
    has_webhook: bool

    # Status
    is_active: bool

    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class TenantUsageResponse(BaseModel):
    """Schema for tenant usage statistics."""

    tenant_id: UUID
    period: str  # "current_month", "last_30_days", etc.

    tokens_used: int
    tokens_limit: int
    tokens_remaining: int
    token_usage_percent: float

    posts_generated: int
    posts_limit: int
    posts_remaining: int
    post_usage_percent: float

    estimated_cost: float
    usage_by_day: list[dict]
