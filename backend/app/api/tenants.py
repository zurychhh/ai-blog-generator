"""
Tenant API endpoints - Manage tenant accounts.
"""

from typing import Optional
from uuid import UUID
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.tenant import Tenant
from app.schemas.tenant import (
    TenantCreate,
    TenantUpdate,
    TenantResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def tenant_to_response(tenant: Tenant) -> TenantResponse:
    """Convert Tenant model to response schema."""
    return TenantResponse(
        id=tenant.id,
        name=tenant.name,
        slug=tenant.slug,
        email=tenant.email,
        ai_provider=tenant.ai_provider,
        ai_model=tenant.ai_model,
        has_api_key=bool(tenant.ai_api_key_encrypted),
        monthly_token_limit=tenant.monthly_token_limit,
        monthly_post_limit=tenant.monthly_post_limit,
        tokens_used_this_month=tenant.tokens_used_this_month,
        posts_generated_this_month=tenant.posts_generated_this_month,
        tokens_remaining=tenant.get_remaining_tokens(),
        posts_remaining=tenant.get_remaining_posts(),
        default_language=tenant.default_language,
        default_tone=tenant.default_tone,
        has_webhook=bool(tenant.webhook_url),
        is_active=tenant.is_active,
        created_at=tenant.created_at,
        updated_at=tenant.updated_at,
    )


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: TenantCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new tenant."""
    # Check if slug is unique
    existing = await db.execute(
        select(Tenant).where(Tenant.slug == tenant_data.slug)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tenant with this slug already exists",
        )

    tenant = Tenant(
        name=tenant_data.name,
        slug=tenant_data.slug,
        email=tenant_data.email,
        ai_provider=tenant_data.ai_provider.value,
        ai_api_key_encrypted=tenant_data.ai_api_key,  # TODO: encrypt
        ai_model=tenant_data.ai_model,
        monthly_token_limit=tenant_data.monthly_token_limit,
        monthly_post_limit=tenant_data.monthly_post_limit,
        default_language=tenant_data.default_language,
        default_tone=tenant_data.default_tone,
        webhook_url=tenant_data.webhook_url,
        webhook_secret=tenant_data.webhook_secret,
    )

    db.add(tenant)
    await db.commit()
    await db.refresh(tenant)

    return tenant_to_response(tenant)


@router.get("/{tenant_id}", response_model=TenantResponse)
async def get_tenant(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get tenant by ID."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant_to_response(tenant)


@router.get("/by-slug/{slug}", response_model=TenantResponse)
async def get_tenant_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
):
    """Get tenant by slug."""
    result = await db.execute(
        select(Tenant).where(Tenant.slug == slug)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    return tenant_to_response(tenant)


@router.put("/{tenant_id}", response_model=TenantResponse)
async def update_tenant(
    tenant_id: UUID,
    update_data: TenantUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing tenant."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)

    if "ai_provider" in update_dict and update_dict["ai_provider"]:
        update_dict["ai_provider"] = update_dict["ai_provider"].value

    if "ai_api_key" in update_dict:
        # TODO: encrypt
        update_dict["ai_api_key_encrypted"] = update_dict.pop("ai_api_key")

    for key, value in update_dict.items():
        setattr(tenant, key, value)

    await db.commit()
    await db.refresh(tenant)

    return tenant_to_response(tenant)


@router.delete("/{tenant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tenant(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a tenant and all associated data."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    await db.delete(tenant)
    await db.commit()


@router.post("/{tenant_id}/reset-usage", response_model=TenantResponse)
async def reset_tenant_usage(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Reset tenant's monthly usage counters (admin action)."""
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    from datetime import datetime

    tenant.tokens_used_this_month = 0
    tenant.posts_generated_this_month = 0
    tenant.usage_reset_at = datetime.utcnow()

    await db.commit()
    await db.refresh(tenant)

    return tenant_to_response(tenant)
