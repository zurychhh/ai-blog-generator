"""Pytest configuration and fixtures."""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app.models import Tenant, Schedule, Post


# Use in-memory SQLite for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="function")
async def async_engine():
    """Create async engine for testing."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async_session = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with async_session() as session:
        yield session


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database override."""

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def sample_tenant(db_session: AsyncSession) -> Tenant:
    """Create a sample tenant for testing."""
    tenant = Tenant(
        id=uuid.uuid4(),
        name="Test Company",
        slug="test-company",
        email="test@example.com",
        ai_provider="claude",
        ai_model="claude-sonnet-4-20250514",
        monthly_token_limit=1000000,
        monthly_post_limit=100,
        tokens_used_this_month=0,
        posts_generated_this_month=0,
        default_language="en",
        default_tone="professional",
        is_active=True,
    )
    db_session.add(tenant)
    await db_session.commit()
    await db_session.refresh(tenant)
    return tenant


@pytest_asyncio.fixture
async def sample_schedule(db_session: AsyncSession, sample_tenant: Tenant) -> Schedule:
    """Create a sample schedule for testing."""
    schedule = Schedule(
        id=uuid.uuid4(),
        tenant_id=sample_tenant.id,
        name="Daily Tech Blog",
        description="Daily technology articles",
        interval="daily",
        publish_hour=10,
        timezone="UTC",
        topics=["AI", "Cloud", "DevOps"],
        target_keywords=["tutorial", "guide"],
        post_length="long",
        language="en",
        tone="professional",
        auto_publish=True,
        min_seo_score=30,
        is_active=True,
        next_run_at=datetime.utcnow() - timedelta(hours=1),  # Due for run
    )
    db_session.add(schedule)
    await db_session.commit()
    await db_session.refresh(schedule)
    return schedule


@pytest_asyncio.fixture
async def sample_post(db_session: AsyncSession, sample_tenant: Tenant, sample_schedule: Schedule) -> Post:
    """Create a sample post for testing."""
    post = Post(
        id=uuid.uuid4(),
        tenant_id=sample_tenant.id,
        schedule_id=sample_schedule.id,
        title="10 Best Practices for AI Development",
        slug="10-best-practices-ai-development",
        content="<h2>Introduction</h2><p>This is a test post about AI development best practices.</p>",
        excerpt="Learn the essential best practices for AI development.",
        meta_title="AI Development Best Practices | Test Blog",
        meta_description="Discover 10 essential best practices for AI development in this comprehensive guide.",
        keywords=["AI", "development", "best practices"],
        seo_score=75,
        readability_score=65.4,
        word_count=1500,
        status="published",
        published_at=datetime.utcnow(),
        tokens_used=2500,
        ai_model="claude-sonnet-4-20250514",
    )
    db_session.add(post)
    await db_session.commit()
    await db_session.refresh(post)
    return post


# Sample content for SEO testing
SAMPLE_CONTENT_GOOD = """
<h2>Introduction to AI Development</h2>
<p>Artificial intelligence has revolutionized the way we build software. In this comprehensive guide, we'll explore the best practices for AI development that every developer should know.</p>

<h2>Understanding the Fundamentals</h2>
<p>Before diving into advanced topics, it's essential to understand the core concepts of machine learning and neural networks. These fundamentals form the foundation of all AI development.</p>

<h3>Key Concepts</h3>
<ul>
<li>Machine Learning algorithms</li>
<li>Neural network architectures</li>
<li>Training and validation</li>
<li>Model optimization</li>
</ul>

<h2>Best Practices for Production</h2>
<p>When deploying AI models to production, consider these important factors:</p>

<ol>
<li>Model versioning and reproducibility</li>
<li>Monitoring and observability</li>
<li>Scalability considerations</li>
<li>Error handling and fallbacks</li>
</ol>

<h2>Conclusion</h2>
<p>Following these AI development best practices will help you build more robust and maintainable systems. Remember to always test thoroughly and iterate based on real-world feedback.</p>
"""

SAMPLE_CONTENT_SHORT = "<p>This is a very short post.</p>"

SAMPLE_CONTENT_NO_HEADINGS = """
<p>This is a post without any headings. It's just paragraphs of text that go on and on without any structure.</p>
<p>Another paragraph here with more content but still no headings to organize the information.</p>
"""
