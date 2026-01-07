"""
Post API endpoints - Manage generated blog posts.
"""

from typing import Optional
from uuid import UUID
from datetime import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.post import Post, PostStatus
from app.models.tenant import Tenant
from app.schemas.post import (
    PostCreate,
    PostUpdate,
    PostResponse,
    PostListResponse,
    PostGenerateRequest,
    PostGenerateResponse,
)
from app.services.seo_service import SEOService

logger = logging.getLogger(__name__)

router = APIRouter()


def post_to_response(post: Post) -> PostResponse:
    """Convert Post model to response schema."""
    return PostResponse(
        id=post.id,
        tenant_id=post.tenant_id,
        schedule_id=post.schedule_id,
        title=post.title,
        slug=post.slug,
        content=post.content,
        excerpt=post.excerpt,
        meta_title=post.meta_title,
        meta_description=post.meta_description,
        keywords=post.keywords or [],
        seo_score=post.seo_score,
        readability_score=post.readability_score,
        keyword_density=post.keyword_density,
        word_count=post.word_count,
        status=post.status,
        scheduled_at=post.scheduled_at,
        published_at=post.published_at,
        published_url=post.published_url,
        tokens_used=post.tokens_used,
        ai_model=post.ai_model,
        generation_cost=post.generation_cost,
        created_at=post.created_at,
        updated_at=post.updated_at,
    )


@router.get("", response_model=PostListResponse)
async def list_posts(
    tenant_id: UUID,  # In production, get from auth
    status_filter: Optional[str] = Query(None, alias="status"),
    schedule_id: Optional[UUID] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List all posts for a tenant with optional filtering."""
    # Build query
    query = select(Post).where(Post.tenant_id == tenant_id)

    if status_filter:
        query = query.where(Post.status == status_filter)

    if schedule_id:
        query = query.where(Post.schedule_id == schedule_id)

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Apply pagination
    query = query.order_by(Post.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    posts = result.scalars().all()

    return PostListResponse(
        items=[post_to_response(p) for p in posts],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=(total + per_page - 1) // per_page,
    )


@router.get("/{post_id}", response_model=PostResponse)
async def get_post(
    post_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get post by ID."""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    return post_to_response(post)


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_data: PostCreate,
    tenant_id: UUID,  # In production, get from auth
    db: AsyncSession = Depends(get_db),
):
    """Create a new post manually (not via schedule)."""
    # Verify tenant exists
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    seo_service = SEOService()

    # Generate slug if not provided
    slug = post_data.slug or seo_service.generate_slug(post_data.title)

    # Calculate word count
    word_count = len(seo_service._strip_html_and_markdown(post_data.content).split())

    post = Post(
        tenant_id=tenant_id,
        title=post_data.title,
        slug=slug,
        content=post_data.content,
        excerpt=seo_service.generate_excerpt(post_data.content),
        meta_title=post_data.meta_title,
        meta_description=post_data.meta_description,
        keywords=post_data.keywords,
        word_count=word_count,
        status=post_data.status.value,
        scheduled_at=post_data.scheduled_at,
        published_at=datetime.utcnow() if post_data.status == PostStatus.PUBLISHED else None,
    )

    db.add(post)
    await db.commit()
    await db.refresh(post)

    return post_to_response(post)


@router.put("/{post_id}", response_model=PostResponse)
async def update_post(
    post_id: UUID,
    update_data: PostUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing post."""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    update_dict = update_data.model_dump(exclude_unset=True)

    if "status" in update_dict and update_dict["status"]:
        update_dict["status"] = update_dict["status"].value

        # Set published_at if publishing
        if update_dict["status"] == PostStatus.PUBLISHED and not post.published_at:
            update_dict["published_at"] = datetime.utcnow()

    for key, value in update_dict.items():
        setattr(post, key, value)

    await db.commit()
    await db.refresh(post)

    return post_to_response(post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a post."""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    await db.delete(post)
    await db.commit()


@router.post("/{post_id}/publish", response_model=PostResponse)
async def publish_post(
    post_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Publish a draft post."""
    result = await db.execute(
        select(Post).where(Post.id == post_id)
    )
    post = result.scalar_one_or_none()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )

    if post.status == PostStatus.PUBLISHED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Post is already published",
        )

    post.status = PostStatus.PUBLISHED
    post.published_at = datetime.utcnow()

    await db.commit()
    await db.refresh(post)

    return post_to_response(post)


@router.post("/generate", response_model=PostGenerateResponse)
async def generate_post(
    request: PostGenerateRequest,
    tenant_id: UUID,  # In production, get from auth
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate a new post on-demand (not via schedule).

    This runs in the background and returns immediately.
    """
    # Verify tenant exists and has quota
    result = await db.execute(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    tenant = result.scalar_one_or_none()

    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found",
        )

    if not tenant.has_tokens_available(5000):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Token quota exceeded",
        )

    if not tenant.has_posts_available(1):
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail="Post quota exceeded",
        )

    # Run generation in background
    background_tasks.add_task(
        _generate_post_task,
        tenant_id=str(tenant_id),
        topic=request.topic,
        keyword=request.keyword,
        length=request.length,
        language=request.language,
        tone=request.tone,
        additional_context=request.additional_context,
        auto_publish=request.auto_publish,
    )

    return PostGenerateResponse(
        success=True,
        status="generating",
    )


async def _generate_post_task(
    tenant_id: str,
    topic: str,
    keyword: Optional[str],
    length: str,
    language: str,
    tone: str,
    additional_context: Optional[str],
    auto_publish: bool,
):
    """Background task for post generation."""
    from app.database import AsyncSessionLocal
    from app.ai import get_ai_client
    from app.services.post_generator import PostGenerator
    from app.services.seo_service import SEOService, calculate_seo_score
    from app.models.usage import UsageLog

    try:
        async with AsyncSessionLocal() as db:
            # Get tenant
            result = await db.execute(
                select(Tenant).where(Tenant.id == UUID(tenant_id))
            )
            tenant = result.scalar_one_or_none()

            if not tenant:
                logger.error(f"Tenant {tenant_id} not found for generation")
                return

            # Initialize AI client
            ai_client = get_ai_client(
                provider=tenant.ai_provider,
                api_key=tenant.ai_api_key_encrypted,
                model=tenant.ai_model,
            )

            # Generate post
            post_generator = PostGenerator(ai_client)
            seo_service = SEOService()

            generation_result = await post_generator.generate_post(
                topic=topic,
                keyword=keyword,
                length=length,
                language=language,
                tone=tone,
                additional_context=additional_context,
            )

            # Calculate SEO score
            readability = seo_service.calculate_readability_score(generation_result["content"])
            keyword_density = seo_service.calculate_keyword_density(
                generation_result["content"],
                generation_result["keywords"]
            )
            seo_score = calculate_seo_score(
                content=generation_result["content"],
                title=generation_result["title"],
                meta_description=generation_result["meta_description"],
                keyword=keyword or "",
                readability=readability,
                keyword_density=keyword_density,
            )

            # Determine status
            if auto_publish and seo_score >= 30:
                post_status = PostStatus.PUBLISHED
                published_at = datetime.utcnow()
            else:
                post_status = PostStatus.DRAFT
                published_at = None

            # Create post
            slug = seo_service.generate_slug(generation_result["title"])

            new_post = Post(
                tenant_id=UUID(tenant_id),
                title=generation_result["title"],
                slug=slug,
                content=generation_result["content"],
                excerpt=seo_service.generate_excerpt(generation_result["content"]),
                meta_title=generation_result["meta_title"],
                meta_description=generation_result["meta_description"],
                keywords=generation_result["keywords"],
                seo_score=seo_score,
                readability_score=readability,
                keyword_density=keyword_density,
                word_count=generation_result["word_count"],
                status=post_status,
                published_at=published_at,
                tokens_used=generation_result["tokens_used"],
                ai_model=generation_result["ai_model"],
                generation_cost=generation_result.get("estimated_cost"),
                topic_source="manual_generation",
            )

            db.add(new_post)

            # Log usage
            usage_log = UsageLog(
                tenant_id=UUID(tenant_id),
                action_type="manual_generation",
                input_tokens=generation_result["tokens_used"] // 2,
                output_tokens=generation_result["tokens_used"] // 2,
                total_tokens=generation_result["tokens_used"],
                estimated_cost=generation_result.get("estimated_cost"),
                ai_provider=tenant.ai_provider,
                ai_model=generation_result["ai_model"],
                post_id=new_post.id,
                metadata={"topic": topic, "keyword": keyword},
            )
            db.add(usage_log)

            # Update tenant usage
            tenant.tokens_used_this_month += generation_result["tokens_used"]
            tenant.posts_generated_this_month += 1

            await db.commit()

            logger.info(f"Generated post {new_post.id} for tenant {tenant_id}")

    except Exception as e:
        logger.error(f"Post generation failed: {e}", exc_info=True)
