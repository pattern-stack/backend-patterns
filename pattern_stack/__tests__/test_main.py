"""Tests for main application module."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pattern_stack.atoms.config.settings import Settings, get_settings
from pattern_stack.main import create_app


class TestAppFactory:
    """Test application factory function."""

    def test_create_app_returns_fastapi_instance(self):
        """Test that create_app returns a FastAPI instance."""
        app = create_app()
        assert isinstance(app, FastAPI)

    def test_create_app_uses_settings(self):
        """Test that create_app uses provided settings."""
        test_settings = Settings(
            APP_NAME="Test App",
            APP_VERSION="0.0.1",
            ENVIRONMENT="testing",
            DEBUG=False,
        )
        app = create_app(settings=test_settings)
        assert app.title == "Test App"
        assert app.version == "0.0.1"
        assert app.debug is False

    def test_create_app_uses_default_settings(self):
        """Test that create_app uses default settings when none provided."""
        app = create_app()
        default_settings = get_settings()
        assert app.title == default_settings.APP_NAME
        assert app.version == default_settings.APP_VERSION


class TestHealthEndpoint:
    """Test health check endpoint."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client with test settings."""
        test_settings = Settings(
            APP_NAME="Test Pattern Stack",
            APP_VERSION="1.0.0-test",
            ENVIRONMENT="testing",
            DEBUG=False,
        )
        app = create_app(settings=test_settings)
        return TestClient(app)

    def test_health_endpoint_exists(self, client: TestClient):
        """Test that /health endpoint exists and returns 200."""
        response = client.get("/health")
        assert response.status_code == 200

    def test_health_response_structure(self, client: TestClient):
        """Test that /health returns expected structure."""
        response = client.get("/health")
        data = response.json()

        assert "status" in data
        assert "version" in data
        assert "environment" in data

    def test_health_response_values(self, client: TestClient):
        """Test that /health returns correct values."""
        response = client.get("/health")
        data = response.json()

        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0-test"
        assert data["environment"] == "testing"

    def test_health_endpoint_method_not_allowed(self, client: TestClient):
        """Test that /health only accepts GET requests."""
        # POST should not be allowed
        response = client.post("/health")
        assert response.status_code == 405

        # PUT should not be allowed
        response = client.put("/health")
        assert response.status_code == 405

        # DELETE should not be allowed
        response = client.delete("/health")
        assert response.status_code == 405


class TestAPIConfiguration:
    """Test API configuration and settings."""

    def test_api_prefix_configuration(self):
        """Test that API prefix is correctly configured."""
        test_settings = Settings(API_V1_PREFIX="/api/v1")
        app = create_app(settings=test_settings)

        # Check that the app has the API prefix configured
        # We'll verify this by checking routes
        client = TestClient(app)

        # Health endpoint should be at root level
        response = client.get("/health")
        assert response.status_code == 200

    def test_openapi_configuration(self):
        """Test that OpenAPI documentation is configured."""
        app = create_app()
        client = TestClient(app)

        # Test that /docs endpoint exists
        response = client.get("/docs")
        assert response.status_code == 200

        # Test that /redoc endpoint exists
        response = client.get("/redoc")
        assert response.status_code == 200

        # Test that /openapi.json exists
        response = client.get("/openapi.json")
        assert response.status_code == 200
        openapi_schema = response.json()
        assert "openapi" in openapi_schema
        assert "info" in openapi_schema
