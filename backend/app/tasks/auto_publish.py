"""
Auto-publish tasks - Automated content generation and publishing pipeline.

This is the CORE functionality of the AI Blog Generator SaaS.
RTB #1: Fully autonomous, hands-off content generation.

Full workflow:
1. DISCOVERY - Select topic from keywords or generate one
2. RESEARCH - AI keyword suggestions (optional)
3. GENERATION - Generate SEO-optimized post
4. VALIDATION - Calculate SEO score (quality gate)
5. PUBLISH - Auto-publish if score >= threshold, otherwise draft
"""

import logging
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from croniter import croniter

from app.models.tenant import Tenant
from app.models.schedule import Schedule
from app.models.post import Post, PostStatus
from app.models.usage import UsageLog
from app.ai import get_ai_client
from app.services.post_generator import PostGenerator
from app.services.seo_service import SEOService, calculate_seo_score

logger = logging.getLogger(__name__)


async def run_auto_publish_workflow(
    schedule_id: str,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Run the 5-phase auto-publish workflow for a schedule.

    This is the main entry point for automated blog generation.
    Called by the cron trigger endpoint or manual run.

    Args:
        schedule_id: Schedule UUID as string
        db: Async database session

    Returns:
        dict with result status:
        {
            "success": bool,
            "post_id": str (if successful),
            "title": str,
            "status": str ("published" or "draft"),
            "seo_score": int,
            "word_count": int,
            "error": str (if failed)
        }
    """
    seo_service = SEOService()

    try:
        # ============================================
        # PHASE 0: SETUP - Load schedule and tenant
        # ============================================
        logger.info(f"Starting auto-publish for schedule {schedule_id}")

        # Get schedule
        result = await db.execute(
            select(Schedule).where(Schedule.id == UUID(schedule_id))
        )
        schedule = result.scalar_one_or_none()

        if not schedule:
            logger.error(f"Schedule {schedule_id} not found")
            return {"success": False, "error": "Schedule not found"}

        if not schedule.is_active:
            logger.info(f"Schedule {schedule_id} is inactive")
            return {"success": False, "error": "Schedule is inactive"}

        # Get tenant
        tenant_result = await db.execute(
            select(Tenant).where(Tenant.id == schedule.tenant_id)
        )
        tenant = tenant_result.scalar_one_or_none()

        if not tenant or not tenant.is_active:
            logger.error(f"Tenant for schedule {schedule_id} not found or inactive")
            await _update_schedule_failed(schedule, db)
            return {"success": False, "error": "Tenant not found or inactive"}

        logger.info(f"Processing schedule '{schedule.name}' for tenant '{tenant.name}'")

        # Check quotas
        if not tenant.has_tokens_available(5000):
            logger.warning(f"Token quota exceeded for tenant {tenant.id}")
            await _update_schedule_failed(schedule, db)
            return {"success": False, "error": "Token quota exceeded"}

        if not tenant.has_posts_available(1):
            logger.warning(f"Post quota exceeded for tenant {tenant.id}")
            await _update_schedule_failed(schedule, db)
            return {"success": False, "error": "Post quota exceeded"}

        # Initialize AI client
        ai_client = get_ai_client(
            provider=tenant.ai_provider,
            api_key=tenant.ai_api_key_encrypted,  # TODO: decrypt
            model=tenant.ai_model,
        )

        # ============================================
        # PHASE 1: DISCOVERY - Select topic
        # ============================================
        logger.info("Phase 1: Topic selection...")

        topic = await _select_topic(schedule, db)
        keyword = await _select_keyword(schedule)

        logger.info(f"Selected topic: '{topic}', keyword: '{keyword}'")

        # ============================================
        # PHASE 2: RESEARCH (Optional)
        # ============================================
        logger.info("Phase 2: Research...")

        # Build additional context
        additional_context = schedule.additional_context or ""
        if schedule.topics:
            additional_context += f"\n\nRelated topics: {', '.join(schedule.topics[:5])}"

        # ============================================
        # PHASE 3: GENERATION - Create the post
        # ============================================
        logger.info("Phase 3: Generating post...")

        post_generator = PostGenerator(ai_client)

        generation_result = await post_generator.generate_post(
            topic=topic,
            keyword=keyword,
            length=schedule.post_length,
            language=schedule.language,
            tone=schedule.tone,
            additional_context=additional_context if additional_context.strip() else None,
        )

        # ============================================
        # PHASE 4: VALIDATION - SEO Quality Gate
        # ============================================
        logger.info("Phase 4: SEO Validation...")

        # Calculate SEO metrics
        readability_score = seo_service.calculate_readability_score(
            generation_result["content"]
        )

        keyword_density = {}
        if generation_result["keywords"]:
            keyword_density = seo_service.calculate_keyword_density(
                generation_result["content"],
                generation_result["keywords"]
            )

        # Calculate overall SEO score (THE QUALITY GATE!)
        seo_score = calculate_seo_score(
            content=generation_result["content"],
            title=generation_result["title"],
            meta_description=generation_result["meta_description"],
            keyword=keyword or "",
            readability=readability_score,
            keyword_density=keyword_density,
        )

        logger.info(f"SEO Score: {seo_score}/100 (threshold: {schedule.min_seo_score})")
        logger.info(f"Readability: {readability_score:.1f}, Word count: {generation_result['word_count']}")

        # Generate slug
        slug = seo_service.generate_slug(generation_result["title"])

        # ============================================
        # PHASE 5: PUBLISH - Save and optionally publish
        # ============================================
        logger.info("Phase 5: Publishing...")

        # Determine status based on auto_publish and SEO score
        if schedule.auto_publish and seo_score >= schedule.min_seo_score:
            status = PostStatus.PUBLISHED
            published_at = datetime.utcnow()
            logger.info("Auto-publishing: SEO score meets threshold")
        else:
            status = PostStatus.DRAFT
            published_at = None
            if seo_score < schedule.min_seo_score:
                logger.warning(f"Saving as draft: SEO score ({seo_score}) below threshold ({schedule.min_seo_score})")
            else:
                logger.info("Saving as draft: auto_publish is disabled")

        # Create post record
        new_post = Post(
            tenant_id=tenant.id,
            schedule_id=schedule.id,
            title=generation_result["title"],
            slug=slug,
            content=generation_result["content"],
            excerpt=seo_service.generate_excerpt(generation_result["content"]),
            meta_title=generation_result["meta_title"],
            meta_description=generation_result["meta_description"],
            keywords=generation_result["keywords"],
            seo_score=seo_score,
            readability_score=readability_score,
            keyword_density=keyword_density,
            word_count=generation_result["word_count"],
            status=status,
            published_at=published_at,
            tokens_used=generation_result["tokens_used"],
            ai_model=generation_result["ai_model"],
            generation_cost=generation_result.get("estimated_cost"),
            topic_source="schedule_keywords" if schedule.target_keywords else "generated",
        )

        db.add(new_post)
        await db.flush()

        # Log usage
        usage_log = UsageLog(
            tenant_id=tenant.id,
            action_type="auto_publish_generation",
            input_tokens=generation_result["tokens_used"] // 2,
            output_tokens=generation_result["tokens_used"] // 2,
            total_tokens=generation_result["tokens_used"],
            estimated_cost=generation_result.get("estimated_cost"),
            ai_provider=tenant.ai_provider,
            ai_model=generation_result["ai_model"],
            schedule_id=schedule.id,
            post_id=new_post.id,
            metadata={
                "topic": topic,
                "keyword": keyword,
                "seo_score": seo_score,
                "auto_published": status == PostStatus.PUBLISHED,
            },
        )
        db.add(usage_log)

        # Update tenant usage
        tenant.tokens_used_this_month += generation_result["tokens_used"]
        tenant.posts_generated_this_month += 1

        # Update schedule statistics
        schedule.last_run_at = datetime.utcnow()
        schedule.total_posts_generated += 1
        if status == PostStatus.PUBLISHED:
            schedule.successful_posts += 1

        # Calculate next run time
        cron = croniter(schedule.get_cron_expression(), datetime.utcnow())
        schedule.next_run_at = cron.get_next(datetime)

        await db.commit()
        await db.refresh(new_post)

        logger.info(f"Successfully created post {new_post.id} (status: {status})")

        return {
            "success": True,
            "post_id": str(new_post.id),
            "title": new_post.title,
            "status": status,
            "seo_score": seo_score,
            "word_count": new_post.word_count,
            "tokens_used": generation_result["tokens_used"],
        }

    except Exception as e:
        await db.rollback()
        logger.error(f"Error in auto-publish for schedule {schedule_id}: {e}", exc_info=True)

        # Try to update failed count
        try:
            result = await db.execute(
                select(Schedule).where(Schedule.id == UUID(schedule_id))
            )
            schedule = result.scalar_one_or_none()
            if schedule:
                await _update_schedule_failed(schedule, db)
        except Exception:
            pass

        return {"success": False, "error": str(e)}


async def _select_topic(schedule: Schedule, db: AsyncSession) -> str:
    """
    Select a topic for the post.

    Priority:
    1. Random from schedule.topics if available
    2. Generate from schedule.target_keywords
    3. Default generic topic

    Args:
        schedule: Schedule config
        db: Database session

    Returns:
        Selected topic string
    """
    import random

    # Option 1: Use predefined topics
    if schedule.topics:
        # Get existing post titles to avoid duplicates
        existing_result = await db.execute(
            select(Post.title).where(Post.schedule_id == schedule.id)
        )
        existing_titles = {row[0].lower() for row in existing_result.fetchall()}

        # Filter out already used topics
        available_topics = [
            t for t in schedule.topics
            if t.lower() not in existing_titles
        ]

        if available_topics:
            return random.choice(available_topics)

    # Option 2: Generate from keywords
    if schedule.target_keywords:
        keyword = random.choice(schedule.target_keywords)
        return f"Complete guide to {keyword}"

    # Option 3: Default
    return "Latest trends and insights"


async def _select_keyword(schedule: Schedule) -> Optional[str]:
    """
    Select main keyword for SEO optimization.

    Args:
        schedule: Schedule config

    Returns:
        Selected keyword or None
    """
    import random

    if schedule.target_keywords:
        return random.choice(schedule.target_keywords)

    return None


async def _update_schedule_failed(schedule: Schedule, db: AsyncSession):
    """Update schedule statistics after failure."""
    schedule.failed_posts += 1
    schedule.last_run_at = datetime.utcnow()

    # Still calculate next run
    cron = croniter(schedule.get_cron_expression(), datetime.utcnow())
    schedule.next_run_at = cron.get_next(datetime)

    await db.commit()


async def get_due_schedules(db: AsyncSession) -> list[Schedule]:
    """
    Get all active schedules that are due for execution.

    Args:
        db: Database session

    Returns:
        List of due schedules
    """
    now = datetime.utcnow()

    result = await db.execute(
        select(Schedule).where(
            Schedule.is_active == True,
            Schedule.next_run_at <= now
        )
    )

    return list(result.scalars().all())
