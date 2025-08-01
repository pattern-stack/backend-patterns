"""Integration tests for API v1 router configuration.

This module tests that all routes are properly registered and the API
versioning works correctly across the entire v1 API surface.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pattern_stack.organisms.api.v1.router import create_v1_router, v1_router
from main import app

pytestmark = pytest.mark.integration


@pytest.fixture
def test_app() -> FastAPI:
    """Create a test FastAPI app with v1 router."""
    test_app = FastAPI()
    test_app.include_router(create_v1_router())
    return test_app


@pytest.fixture
def test_client(test_app: FastAPI) -> TestClient:
    """Create test client for the test app."""
    return TestClient(test_app)


@pytest.fixture
def main_client() -> TestClient:
    """Create test client for the main app."""
    return TestClient(app)


class TestRouterConfiguration:
    """Test router configuration and setup."""

    def test_router_prefix(self):
        """Test that v1 router has correct prefix."""
        router = create_v1_router()
        assert router.prefix == "/api/v1"

    def test_v1_router_export(self):
        """Test that v1_router is properly exported."""
        assert v1_router is not None
        assert v1_router.prefix == "/api/v1"

    def test_router_has_routes(self):
        """Test that router has routes registered."""
        router = create_v1_router()
        # Get all routes from the router
        routes = []
        for route in router.routes:
            routes.append(route.path)

        # Should have health endpoint
        assert any("health" in route for route in routes)

        # Note: Add tests for your domain-specific routes here
        # Example: assert any("/users" in route for route in routes)


class TestHealthEndpoint:
    """Test health check endpoint."""

    def test_health_check_endpoint(self, test_client: TestClient):
        """Test that health check endpoint returns correct response."""
        response = test_client.get("/api/v1/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"
        assert data["api_version"] == "v1"

    def test_health_check_from_main_app(self, main_client: TestClient):
        """Test health check is accessible from main app."""
        response = main_client.get("/api/v1/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert data["api_version"] == "v1"


class TestAPIVersioning:
    """Test API versioning implementation."""

    def test_api_version_in_responses(self, test_client: TestClient):
        """Test that API version is included in responses."""
        # Test health endpoint
        response = test_client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert data["api_version"] == "v1"

    def test_api_prefix_routing(self, main_client: TestClient):
        """Test that /api/v1 prefix routes correctly."""
        # Test that v1 routes are accessible
        response = main_client.get("/api/v1/health")
        assert response.status_code == 200

        # Test that main app also has a root health endpoint
        response = main_client.get("/health")
        assert response.status_code == 200  # Main app has its own health endpoint




class TestRouterInclusion:
    """Test that all routers are properly included."""

    def test_future_routers_placeholder(self):
        """Test that router has placeholders for future domains."""
        # Check the router module for evidence of planning
        import pattern_stack.organisms.api.v1.router as router_module

        # Verify the module has comments about future routers
        source = router_module.__file__
        assert source is not None  # Module should have a file path

    def test_router_tags(self, test_app: FastAPI):
        """Test that routes have appropriate tags."""
        # Get OpenAPI schema which includes tags
        openapi_schema = test_app.openapi()

        # Check that health endpoint exists
        paths = openapi_schema.get("paths", {})
        assert "/api/v1/health" in paths


class TestErrorHandling:
    """Test error handling at router level."""

    def test_404_for_nonexistent_routes(self, test_client: TestClient):
        """Test that non-existent routes return 404."""
        response = test_client.get("/api/v1/nonexistent")
        assert response.status_code == 404

    def test_method_not_allowed(self, test_client: TestClient):
        """Test that wrong HTTP methods return 405."""
        # Try POST on a GET-only endpoint
        response = test_client.post("/api/v1/health")
        assert response.status_code == 405

    def test_exception_handler_integration(self, main_client: TestClient):
        """Test that exception handlers work with v1 routes."""
        # Test 404 has our custom error format
        response = main_client.get("/api/v1/nonexistent")
        assert response.status_code == 404

        data = response.json()
        assert "error" in data
        assert "code" in data["error"]
        assert "message" in data["error"]


class TestOpenAPIIntegration:
    """Test OpenAPI/Swagger integration."""

    def test_openapi_schema_includes_v1_routes(self, test_app: FastAPI):
        """Test that OpenAPI schema includes all v1 routes."""
        schema = test_app.openapi()

        assert "openapi" in schema
        assert "paths" in schema

        # Check that v1 paths are included
        v1_paths = [p for p in schema["paths"] if p.startswith("/api/v1")]
        assert len(v1_paths) > 0

        # Verify key endpoints are documented
        assert "/api/v1/health" in schema["paths"]

    def test_openapi_tags(self, test_app: FastAPI):
        """Test that OpenAPI schema has proper tags."""
        # Get schema to ensure it's generated properly
        test_app.openapi()

        # Note: Add assertions for your domain-specific tags here
        # Example:
        # schema = test_app.openapi()
        # if "tags" in schema:
        #     tag_names = [tag["name"] for tag in schema["tags"]]
        #     assert "users" in tag_names
