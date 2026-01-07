"""
Health check endpoints.
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check endpoint."""
    return {"status": "healthy", "service": "ai-blog-generator"}


@router.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "AI Blog Generator API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health",
    }
