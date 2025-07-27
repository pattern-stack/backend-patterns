"""Tests for main application."""

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client() -> TestClient:
    """Create test client for main app."""
    return TestClient(app)


def test_root_endpoint(client: TestClient):
    """Test root endpoint returns welcome message."""
    response = client.get("/")
    assert response.status_code == 200

    data = response.json()
    assert "message" in data
    assert "version" in data
    assert "environment" in data
    assert "docs" in data
    assert "api" in data
    assert data["docs"] == "/docs"
    assert data["api"] == "/api/v1"


def test_health_endpoint(client: TestClient):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"


def test_api_v1_endpoints_accessible(client: TestClient):
    """Test that API v1 endpoints are accessible from main app."""
    # Test health endpoint which is the main v1 endpoint
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    data = response.json()
    assert data["status"] == "healthy"
    assert data["api_version"] == "v1"


def test_exception_handlers_registered(client: TestClient):
    """Test that exception handlers are properly registered.

    This tests that a 404 from FastAPI is properly formatted.
    """
    response = client.get("/nonexistent")
    assert response.status_code == 404

    # Should have our custom error format
    data = response.json()
    assert "error" in data
    assert "code" in data["error"]
    assert "message" in data["error"]
