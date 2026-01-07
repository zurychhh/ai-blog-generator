"""
AI Blog Generator - FastAPI Application Entry Point.

A standalone SaaS for automated, SEO-optimized blog post generation.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.api import api_router

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - startup and shutdown events."""
    # Startup
    logger.info(f"Starting {settings.APP_NAME}...")
    logger.info(f"Environment: {settings.APP_ENV}")
    logger.info(f"Debug: {settings.DEBUG}")

    # Initialize database tables (in production, use Alembic migrations)
    if settings.APP_ENV == "development":
        await init_db()
        logger.info("Database tables initialized")

    yield

    # Shutdown
    logger.info("Shutting down...")
    await close_db()


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="""
    ## AI Blog Generator API

    Automated, SEO-optimized blog post generation service.

    ### Key Features:
    - **Multi-tenant** - Support multiple clients with isolated data
    - **Auto-scheduler** - Cron-based automatic post generation (RTB #1)
    - **SEO Scoring** - Quality gate before auto-publishing (RTB #2)
    - **AI Agnostic** - Supports Claude and OpenAI

    ### Main Endpoints:
    - `POST /api/v1/schedules/trigger-due` - Cron trigger for due schedules
    - `POST /api/v1/schedules/{id}/run` - Manual trigger for a schedule
    - `POST /api/v1/posts/generate` - On-demand post generation

    ### Authentication:
    - Cron endpoints require `X-Cron-Secret` header
    - Other endpoints require tenant_id (auth to be implemented)
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "health": f"{settings.API_PREFIX}/health",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
