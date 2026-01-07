"""Tests for API endpoints."""

import pytest
from httpx import AsyncClient

from app.models import Tenant, Schedule, Post


class TestHealthEndpoints:
    """Test health check endpoints."""

    @pytest.mark.asyncio
    async def test_health_check(self, client: AsyncClient):
        """Health endpoint should return OK."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data

    @pytest.mark.asyncio
    async def test_readiness_check(self, client: AsyncClient):
        """Readiness endpoint should return OK."""
        response = await client.get("/health/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"


class TestTenantEndpoints:
    """Test tenant CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_create_tenant(self, client: AsyncClient):
        """Should create a new tenant."""
        tenant_data = {
            "name": "New Company",
            "slug": "new-company",
            "email": "contact@newcompany.com",
            "ai_provider": "claude",
            "monthly_post_limit": 50,
            "default_language": "en",
            "default_tone": "professional",
        }

        response = await client.post("/api/v1/tenants", json=tenant_data)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Company"
        assert data["slug"] == "new-company"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_tenant_duplicate_slug(self, client: AsyncClient, sample_tenant: Tenant):
        """Should reject duplicate slug."""
        tenant_data = {
            "name": "Another Company",
            "slug": sample_tenant.slug,  # Duplicate
            "email": "other@company.com",
        }

        response = await client.post("/api/v1/tenants", json=tenant_data)
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_list_tenants(self, client: AsyncClient, sample_tenant: Tenant):
        """Should list all tenants."""
        response = await client.get("/api/v1/tenants")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(t["id"] == str(sample_tenant.id) for t in data)

    @pytest.mark.asyncio
    async def test_get_tenant(self, client: AsyncClient, sample_tenant: Tenant):
        """Should get tenant by ID."""
        response = await client.get(f"/api/v1/tenants/{sample_tenant.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(sample_tenant.id)
        assert data["name"] == sample_tenant.name

    @pytest.mark.asyncio
    async def test_get_tenant_not_found(self, client: AsyncClient):
        """Should return 404 for non-existent tenant."""
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = await client.get(f"/api/v1/tenants/{fake_id}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_tenant(self, client: AsyncClient, sample_tenant: Tenant):
        """Should update tenant."""
        update_data = {
            "name": "Updated Company Name",
            "monthly_post_limit": 200,
        }

        response = await client.patch(
            f"/api/v1/tenants/{sample_tenant.id}",
            json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Company Name"
        assert data["monthly_post_limit"] == 200


class TestScheduleEndpoints:
    """Test schedule CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_create_schedule(self, client: AsyncClient, sample_tenant: Tenant):
        """Should create a new schedule."""
        schedule_data = {
            "tenant_id": str(sample_tenant.id),
            "name": "Weekly Newsletter",
            "description": "Weekly tech newsletter",
            "interval": "weekly",
            "publish_hour": 9,
            "timezone": "Europe/Warsaw",
            "topics": ["Tech News", "AI Updates"],
            "target_keywords": ["newsletter", "tech"],
            "post_length": "medium",
            "language": "en",
            "tone": "informative",
            "auto_publish": True,
            "min_seo_score": 35,
        }

        response = await client.post("/api/v1/schedules", json=schedule_data)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Weekly Newsletter"
        assert data["interval"] == "weekly"
        assert "id" in data

    @pytest.mark.asyncio
    async def test_list_schedules(self, client: AsyncClient, sample_schedule: Schedule):
        """Should list schedules for tenant."""
        response = await client.get(
            f"/api/v1/schedules?tenant_id={sample_schedule.tenant_id}"
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_get_schedule(self, client: AsyncClient, sample_schedule: Schedule):
        """Should get schedule by ID."""
        response = await client.get(f"/api/v1/schedules/{sample_schedule.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(sample_schedule.id)
        assert data["name"] == sample_schedule.name

    @pytest.mark.asyncio
    async def test_update_schedule(self, client: AsyncClient, sample_schedule: Schedule):
        """Should update schedule."""
        update_data = {
            "name": "Updated Schedule Name",
            "publish_hour": 14,
            "is_active": False,
        }

        response = await client.patch(
            f"/api/v1/schedules/{sample_schedule.id}",
            json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Schedule Name"
        assert data["publish_hour"] == 14
        assert data["is_active"] is False

    @pytest.mark.asyncio
    async def test_delete_schedule(self, client: AsyncClient, sample_schedule: Schedule):
        """Should delete schedule."""
        response = await client.delete(f"/api/v1/schedules/{sample_schedule.id}")
        assert response.status_code == 204

        # Verify deleted
        response = await client.get(f"/api/v1/schedules/{sample_schedule.id}")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_trigger_due_schedules_no_secret(self, client: AsyncClient):
        """Should reject trigger without secret."""
        response = await client.post("/api/v1/schedules/trigger-due")
        assert response.status_code == 401

    @pytest.mark.asyncio
    async def test_trigger_due_schedules_invalid_secret(self, client: AsyncClient):
        """Should reject trigger with invalid secret."""
        response = await client.post(
            "/api/v1/schedules/trigger-due",
            headers={"X-Cron-Secret": "invalid-secret"}
        )
        assert response.status_code == 401


class TestPostEndpoints:
    """Test post CRUD endpoints."""

    @pytest.mark.asyncio
    async def test_list_posts(self, client: AsyncClient, sample_post: Post):
        """Should list posts for tenant."""
        response = await client.get(
            f"/api/v1/posts?tenant_id={sample_post.tenant_id}"
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

    @pytest.mark.asyncio
    async def test_list_posts_filter_status(self, client: AsyncClient, sample_post: Post):
        """Should filter posts by status."""
        response = await client.get(
            f"/api/v1/posts?tenant_id={sample_post.tenant_id}&status=published"
        )
        assert response.status_code == 200
        data = response.json()
        assert all(p["status"] == "published" for p in data)

    @pytest.mark.asyncio
    async def test_get_post(self, client: AsyncClient, sample_post: Post):
        """Should get post by ID."""
        response = await client.get(f"/api/v1/posts/{sample_post.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(sample_post.id)
        assert data["title"] == sample_post.title

    @pytest.mark.asyncio
    async def test_get_post_json(self, client: AsyncClient, sample_post: Post):
        """Should get post as JSON for CMS integration."""
        response = await client.get(f"/api/v1/posts/{sample_post.id}/json")
        assert response.status_code == 200
        data = response.json()
        assert "title" in data
        assert "content" in data
        assert "meta_title" in data
        assert "meta_description" in data
        assert "keywords" in data
        assert "seo_score" in data

    @pytest.mark.asyncio
    async def test_update_post_status(self, client: AsyncClient, sample_post: Post):
        """Should update post status."""
        update_data = {"status": "draft"}

        response = await client.patch(
            f"/api/v1/posts/{sample_post.id}",
            json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "draft"

    @pytest.mark.asyncio
    async def test_update_post_content(self, client: AsyncClient, sample_post: Post):
        """Should update post content."""
        update_data = {
            "title": "Updated Post Title",
            "content": "<p>Updated content here.</p>",
            "meta_description": "Updated meta description for the post.",
        }

        response = await client.patch(
            f"/api/v1/posts/{sample_post.id}",
            json=update_data
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "Updated Post Title"

    @pytest.mark.asyncio
    async def test_delete_post(self, client: AsyncClient, sample_post: Post):
        """Should delete post."""
        response = await client.delete(f"/api/v1/posts/{sample_post.id}")
        assert response.status_code == 204

        # Verify deleted
        response = await client.get(f"/api/v1/posts/{sample_post.id}")
        assert response.status_code == 404


class TestAPIDocumentation:
    """Test API documentation endpoints."""

    @pytest.mark.asyncio
    async def test_openapi_schema(self, client: AsyncClient):
        """OpenAPI schema should be available."""
        response = await client.get("/openapi.json")
        assert response.status_code == 200
        data = response.json()
        assert "openapi" in data
        assert "paths" in data
        assert "info" in data

    @pytest.mark.asyncio
    async def test_swagger_ui(self, client: AsyncClient):
        """Swagger UI should be available."""
        response = await client.get("/docs")
        assert response.status_code == 200
        assert "swagger" in response.text.lower()
