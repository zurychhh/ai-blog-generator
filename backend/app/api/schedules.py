"""
Schedule API endpoints - Manage automatic post scheduling.

Key endpoints:
- CRUD for schedules
- POST /schedules/{id}/run - Manual trigger
- POST /schedules/trigger-due - Cron trigger for all due schedules (RTB #1)
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
import logging

from fastapi import APIRouter, Depends, HTTPException, status, Header, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from croniter import croniter

from app.database import get_db
from app.config import settings
from app.models.schedule import Schedule
from app.models.tenant import Tenant
from app.schemas.schedule import (
    ScheduleCreate,
    ScheduleUpdate,
    ScheduleResponse,
    ScheduleListResponse,
    ScheduleRunResponse,
    ScheduleStats,
)

logger = logging.getLogger(__name__)

router = APIRouter()


def schedule_to_response(schedule: Schedule) -> ScheduleResponse:
    """Convert Schedule model to response schema."""
    return ScheduleResponse(
        id=schedule.id,
        tenant_id=schedule.tenant_id,
        name=schedule.name,
        description=schedule.description,
        interval=schedule.interval,
        interval_display=schedule.get_interval_display(),
        publish_hour=schedule.publish_hour,
        timezone=schedule.timezone,
        cron_expression=schedule.get_cron_expression(),
        target_keywords=schedule.target_keywords or [],
        exclude_keywords=schedule.exclude_keywords or [],
        topics=schedule.topics or [],
        post_length=schedule.post_length,
        language=schedule.language,
        tone=schedule.tone,
        auto_publish=schedule.auto_publish,
        min_seo_score=schedule.min_seo_score,
        is_active=schedule.is_active,
        last_run_at=schedule.last_run_at,
        next_run_at=schedule.next_run_at,
        total_posts_generated=schedule.total_posts_generated,
        successful_posts=schedule.successful_posts,
        failed_posts=schedule.failed_posts,
        success_rate=schedule.get_success_rate(),
        created_at=schedule.created_at,
        updated_at=schedule.updated_at,
    )


def calculate_next_run(cron_expr: str, from_time: datetime = None) -> datetime:
    """Calculate next run time based on cron expression."""
    if from_time is None:
        from_time = datetime.utcnow()
    cron = croniter(cron_expr, from_time)
    return cron.get_next(datetime)


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    schedule_data: ScheduleCreate,
    tenant_id: UUID,  # In production, get from auth
    db: AsyncSession = Depends(get_db),
):
    """Create a new automatic post schedule."""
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

    # Create schedule
    schedule = Schedule(
        tenant_id=tenant_id,
        name=schedule_data.name,
        description=schedule_data.description,
        interval=schedule_data.interval.value,
        publish_hour=schedule_data.publish_hour,
        timezone=schedule_data.timezone,
        custom_cron=schedule_data.custom_cron,
        target_keywords=schedule_data.target_keywords,
        exclude_keywords=schedule_data.exclude_keywords,
        topics=schedule_data.topics,
        post_length=schedule_data.post_length.value,
        language=schedule_data.language,
        tone=schedule_data.tone,
        auto_publish=schedule_data.auto_publish,
        min_seo_score=schedule_data.min_seo_score,
        additional_context=schedule_data.additional_context,
        is_active=schedule_data.is_active,
    )

    # Calculate next run time
    schedule.next_run_at = calculate_next_run(schedule.get_cron_expression())

    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)

    return schedule_to_response(schedule)


@router.get("", response_model=ScheduleListResponse)
async def list_schedules(
    tenant_id: UUID,  # In production, get from auth
    db: AsyncSession = Depends(get_db),
):
    """List all schedules for a tenant."""
    result = await db.execute(
        select(Schedule)
        .where(Schedule.tenant_id == tenant_id)
        .order_by(Schedule.created_at.desc())
    )
    schedules = result.scalars().all()

    return ScheduleListResponse(
        items=[schedule_to_response(s) for s in schedules],
        total=len(schedules),
    )


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get schedule by ID."""
    result = await db.execute(
        select(Schedule).where(Schedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    return schedule_to_response(schedule)


@router.put("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: UUID,
    update_data: ScheduleUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an existing schedule."""
    result = await db.execute(
        select(Schedule).where(Schedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    # Update fields
    update_dict = update_data.model_dump(exclude_unset=True)

    if "interval" in update_dict and update_dict["interval"]:
        update_dict["interval"] = update_dict["interval"].value
    if "post_length" in update_dict and update_dict["post_length"]:
        update_dict["post_length"] = update_dict["post_length"].value

    for key, value in update_dict.items():
        setattr(schedule, key, value)

    # Recalculate next run if timing changed
    if "interval" in update_dict or "publish_hour" in update_dict or "custom_cron" in update_dict:
        schedule.next_run_at = calculate_next_run(schedule.get_cron_expression())

    await db.commit()
    await db.refresh(schedule)

    return schedule_to_response(schedule)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a schedule."""
    result = await db.execute(
        select(Schedule).where(Schedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    await db.delete(schedule)
    await db.commit()


@router.post("/{schedule_id}/run", response_model=ScheduleRunResponse)
async def run_schedule_now(
    schedule_id: UUID,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """Manually trigger a schedule to run now."""
    result = await db.execute(
        select(Schedule).where(Schedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    # Trigger in background
    background_tasks.add_task(
        _run_auto_publish_for_schedule,
        str(schedule_id)
    )

    return ScheduleRunResponse(
        success=True,
        message="Task started in background",
        task_id=str(schedule_id),
    )


@router.post("/{schedule_id}/toggle", response_model=ScheduleResponse)
async def toggle_schedule(
    schedule_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """Toggle schedule active/inactive status."""
    result = await db.execute(
        select(Schedule).where(Schedule.id == schedule_id)
    )
    schedule = result.scalar_one_or_none()

    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )

    schedule.is_active = not schedule.is_active

    if schedule.is_active:
        schedule.next_run_at = calculate_next_run(schedule.get_cron_expression())
    else:
        schedule.next_run_at = None

    await db.commit()
    await db.refresh(schedule)

    return schedule_to_response(schedule)


# ============================================================================
# CRON TRIGGER ENDPOINT (RTB #1 - The key to autonomous operation!)
# ============================================================================

@router.post("/trigger-due", status_code=status.HTTP_202_ACCEPTED)
async def trigger_due_schedules(
    background_tasks: BackgroundTasks,
    x_cron_secret: Optional[str] = Header(None, alias="X-Cron-Secret"),
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger all schedules that are due for execution.

    This endpoint is the CORE of the autonomous system (RTB #1).
    Called by external cron services (GitHub Actions, cron-job.org, etc.) every hour.

    Authentication: X-Cron-Secret header must match CRON_SECRET env variable.

    Returns immediately with 202 Accepted, processing happens in background.
    """
    # Verify cron secret
    expected_secret = settings.CRON_SECRET or settings.JWT_SECRET
    if x_cron_secret != expected_secret:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid cron secret"
        )

    now = datetime.utcnow()

    # Get all active schedules that are due
    result = await db.execute(
        select(Schedule).where(
            Schedule.is_active == True,
            Schedule.next_run_at <= now
        )
    )
    due_schedules = result.scalars().all()

    triggered_ids = []

    for schedule in due_schedules:
        try:
            # Update next_run_at immediately to prevent double-triggering
            schedule.next_run_at = calculate_next_run(schedule.get_cron_expression())
            await db.commit()

            # Add to background tasks
            background_tasks.add_task(
                _run_auto_publish_for_schedule,
                str(schedule.id)
            )
            triggered_ids.append(str(schedule.id))
            logger.info(f"Triggered auto-publish for schedule {schedule.id}")

        except Exception as e:
            logger.error(f"Error triggering schedule {schedule.id}: {e}")
            continue

    logger.info(f"Trigger-due: checked {len(due_schedules)} due schedules, triggered {len(triggered_ids)}")

    return {
        "status": "accepted",
        "message": f"Triggered {len(triggered_ids)} schedule(s)",
        "triggered_schedules": triggered_ids,
        "checked_at": now.isoformat(),
    }


async def _run_auto_publish_for_schedule(schedule_id: str):
    """
    Run auto-publish workflow for a single schedule.
    Creates its own database session.
    """
    from app.tasks.auto_publish import run_auto_publish_workflow
    from app.database import AsyncSessionLocal

    try:
        async with AsyncSessionLocal() as db:
            result = await run_auto_publish_workflow(schedule_id, db)
            logger.info(f"Auto-publish completed for schedule {schedule_id}: {result}")
            return result
    except Exception as e:
        logger.error(f"Auto-publish failed for schedule {schedule_id}: {e}", exc_info=True)
        return {"success": False, "error": str(e)}
