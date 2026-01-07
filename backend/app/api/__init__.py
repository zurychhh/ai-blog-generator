"""
API routes module.
"""

from fastapi import APIRouter

from app.api.schedules import router as schedules_router
from app.api.posts import router as posts_router
from app.api.tenants import router as tenants_router
from app.api.health import router as health_router

api_router = APIRouter()

api_router.include_router(health_router, tags=["Health"])
api_router.include_router(tenants_router, prefix="/tenants", tags=["Tenants"])
api_router.include_router(schedules_router, prefix="/schedules", tags=["Schedules"])
api_router.include_router(posts_router, prefix="/posts", tags=["Posts"])

__all__ = ["api_router"]
