"""Tests for auto-publish pipeline - RTB #1 (Autoscheduler)."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
import uuid

from app.models import Tenant, Schedule, Post
from app.tasks.auto_publish import (
    run_auto_publish_workflow,
    get_due_schedules,
    select_topic,
    calculate_next_run,
)


class TestTopicSelection:
    """Test topic selection logic."""

    def test_select_from_topics_list(self):
        """Should select topic from schedule's topics list."""
        schedule = MagicMock()
        schedule.topics = ["AI", "Cloud", "DevOps"]
        schedule.target_keywords = ["tutorial", "guide"]
        schedule.total_posts_generated = 0

        topic = select_topic(schedule)

        # Should be one of the topics
        assert topic in schedule.topics

    def test_rotate_through_topics(self):
        """Should rotate through topics based on posts generated."""
        schedule = MagicMock()
        schedule.topics = ["AI", "Cloud", "DevOps"]
        schedule.target_keywords = []

        # First post
        schedule.total_posts_generated = 0
        topic1 = select_topic(schedule)

        # Second post
        schedule.total_posts_generated = 1
        topic2 = select_topic(schedule)

        # Third post
        schedule.total_posts_generated = 2
        topic3 = select_topic(schedule)

        # Should rotate through topics
        assert topic1 == "AI"
        assert topic2 == "Cloud"
        assert topic3 == "DevOps"

    def test_select_with_no_topics(self):
        """Should generate generic topic when no topics configured."""
        schedule = MagicMock()
        schedule.topics = []
        schedule.target_keywords = ["python", "programming"]
        schedule.total_posts_generated = 0

        topic = select_topic(schedule)

        # Should contain a keyword
        assert any(kw in topic.lower() for kw in schedule.target_keywords) or "blog" in topic.lower()


class TestNextRunCalculation:
    """Test next run time calculation."""

    def test_daily_schedule(self):
        """Daily schedule should run tomorrow at specified hour."""
        schedule = MagicMock()
        schedule.interval = "daily"
        schedule.publish_hour = 10
        schedule.timezone = "UTC"
        schedule.custom_cron = None

        next_run = calculate_next_run(schedule)

        assert next_run is not None
        assert next_run > datetime.utcnow()
        # Should be within 24 hours
        assert next_run < datetime.utcnow() + timedelta(days=2)

    def test_weekly_schedule(self):
        """Weekly schedule should run next week."""
        schedule = MagicMock()
        schedule.interval = "weekly"
        schedule.publish_hour = 10
        schedule.timezone = "UTC"
        schedule.custom_cron = None

        next_run = calculate_next_run(schedule)

        assert next_run is not None
        assert next_run > datetime.utcnow()
        # Should be within 7 days
        assert next_run < datetime.utcnow() + timedelta(days=8)

    def test_monthly_schedule(self):
        """Monthly schedule should run next month."""
        schedule = MagicMock()
        schedule.interval = "monthly"
        schedule.publish_hour = 10
        schedule.timezone = "UTC"
        schedule.custom_cron = None

        next_run = calculate_next_run(schedule)

        assert next_run is not None
        assert next_run > datetime.utcnow()
        # Should be within ~32 days
        assert next_run < datetime.utcnow() + timedelta(days=35)


class TestGetDueSchedules:
    """Test due schedule retrieval."""

    @pytest.mark.asyncio
    async def test_get_due_schedules(self, db_session, sample_schedule: Schedule):
        """Should find schedules that are due."""
        # Make schedule due
        sample_schedule.next_run_at = datetime.utcnow() - timedelta(hours=1)
        sample_schedule.is_active = True
        await db_session.commit()

        schedules = await get_due_schedules(db_session)

        assert len(schedules) >= 1
        assert any(s.id == sample_schedule.id for s in schedules)

    @pytest.mark.asyncio
    async def test_skip_inactive_schedules(self, db_session, sample_schedule: Schedule):
        """Should skip inactive schedules."""
        sample_schedule.next_run_at = datetime.utcnow() - timedelta(hours=1)
        sample_schedule.is_active = False
        await db_session.commit()

        schedules = await get_due_schedules(db_session)

        assert not any(s.id == sample_schedule.id for s in schedules)

    @pytest.mark.asyncio
    async def test_skip_future_schedules(self, db_session, sample_schedule: Schedule):
        """Should skip schedules not yet due."""
        sample_schedule.next_run_at = datetime.utcnow() + timedelta(hours=1)
        sample_schedule.is_active = True
        await db_session.commit()

        schedules = await get_due_schedules(db_session)

        assert not any(s.id == sample_schedule.id for s in schedules)


class TestAutoPublishWorkflow:
    """Test the full auto-publish workflow."""

    @pytest.mark.asyncio
    async def test_workflow_success_auto_publish(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should create and auto-publish post with good SEO score."""
        # Mock the AI client
        mock_ai_response = {
            "title": "10 AI Development Best Practices for 2025",
            "content": "<h2>Introduction</h2><p>AI development has evolved significantly...</p>" * 10,
            "meta_title": "AI Development Best Practices | Tech Blog",
            "meta_description": "Discover the top 10 AI development best practices that will help you build better AI systems in 2025.",
            "excerpt": "Learn essential AI development best practices.",
            "keywords": ["AI", "development", "best practices"],
        }

        with patch("app.tasks.auto_publish.get_ai_client") as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_structured.return_value = (mock_ai_response, 1500)
            mock_get_client.return_value = mock_client

            # Mock SEO score to pass threshold
            with patch("app.tasks.auto_publish.calculate_seo_score", return_value=75):
                result = await run_auto_publish_workflow(
                    str(sample_schedule.id), db_session
                )

        assert result["success"] is True
        assert "post_id" in result
        assert result.get("status") == "published"  # Auto-published due to high SEO score

    @pytest.mark.asyncio
    async def test_workflow_draft_low_seo_score(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should save as draft when SEO score is below threshold."""
        mock_ai_response = {
            "title": "Short Title",
            "content": "<p>Very short content.</p>",
            "meta_title": "Short",
            "meta_description": "Brief.",
            "excerpt": "Short.",
            "keywords": [],
        }

        with patch("app.tasks.auto_publish.get_ai_client") as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_structured.return_value = (mock_ai_response, 500)
            mock_get_client.return_value = mock_client

            # Mock SEO score to fail threshold
            with patch("app.tasks.auto_publish.calculate_seo_score", return_value=20):
                result = await run_auto_publish_workflow(
                    str(sample_schedule.id), db_session
                )

        assert result["success"] is True
        assert "post_id" in result
        assert result.get("status") == "draft"  # Saved as draft due to low SEO score

    @pytest.mark.asyncio
    async def test_workflow_respects_auto_publish_setting(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should respect auto_publish=False setting."""
        sample_schedule.auto_publish = False
        await db_session.commit()

        mock_ai_response = {
            "title": "Great AI Article",
            "content": "<h2>Intro</h2><p>Great content...</p>" * 10,
            "meta_title": "Great AI Article | Blog",
            "meta_description": "A comprehensive guide to AI development with best practices and examples.",
            "excerpt": "Learn about AI.",
            "keywords": ["AI"],
        }

        with patch("app.tasks.auto_publish.get_ai_client") as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_structured.return_value = (mock_ai_response, 1500)
            mock_get_client.return_value = mock_client

            with patch("app.tasks.auto_publish.calculate_seo_score", return_value=85):
                result = await run_auto_publish_workflow(
                    str(sample_schedule.id), db_session
                )

        # Even with high SEO score, should be draft because auto_publish=False
        assert result["success"] is True
        assert result.get("status") == "draft"

    @pytest.mark.asyncio
    async def test_workflow_updates_schedule_stats(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should update schedule statistics."""
        initial_posts = sample_schedule.total_posts_generated

        mock_ai_response = {
            "title": "Test Post",
            "content": "<p>Test content.</p>",
            "meta_title": "Test",
            "meta_description": "Test description.",
            "excerpt": "Test.",
            "keywords": [],
        }

        with patch("app.tasks.auto_publish.get_ai_client") as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_structured.return_value = (mock_ai_response, 500)
            mock_get_client.return_value = mock_client

            with patch("app.tasks.auto_publish.calculate_seo_score", return_value=50):
                await run_auto_publish_workflow(str(sample_schedule.id), db_session)

        await db_session.refresh(sample_schedule)

        assert sample_schedule.total_posts_generated == initial_posts + 1
        assert sample_schedule.last_run_at is not None
        assert sample_schedule.next_run_at is not None

    @pytest.mark.asyncio
    async def test_workflow_handles_ai_error(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should handle AI client errors gracefully."""
        with patch("app.tasks.auto_publish.get_ai_client") as mock_get_client:
            mock_client = AsyncMock()
            mock_client.generate_structured.side_effect = Exception("AI API Error")
            mock_get_client.return_value = mock_client

            result = await run_auto_publish_workflow(str(sample_schedule.id), db_session)

        assert result["success"] is False
        assert "error" in result

        await db_session.refresh(sample_schedule)
        assert sample_schedule.failed_posts > 0

    @pytest.mark.asyncio
    async def test_workflow_inactive_tenant(
        self, db_session, sample_tenant: Tenant, sample_schedule: Schedule
    ):
        """Workflow should skip if tenant is inactive."""
        sample_tenant.is_active = False
        await db_session.commit()

        result = await run_auto_publish_workflow(str(sample_schedule.id), db_session)

        assert result["success"] is False
        assert "inactive" in result.get("error", "").lower()

    @pytest.mark.asyncio
    async def test_workflow_schedule_not_found(self, db_session):
        """Workflow should handle missing schedule."""
        fake_id = str(uuid.uuid4())

        result = await run_auto_publish_workflow(fake_id, db_session)

        assert result["success"] is False
        assert "not found" in result.get("error", "").lower()
