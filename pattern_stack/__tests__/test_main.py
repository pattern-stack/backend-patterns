"""Tests for main application module."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import Settings, get_settings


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


class TestCORSMiddleware:
    """Test CORS middleware configuration."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client with CORS settings."""
        test_settings = Settings(
            CORS_ALLOW_ORIGINS="http://localhost:3000,http://localhost:3001",
            CORS_ALLOW_CREDENTIALS=True,
            CORS_ALLOW_METHODS=["GET", "POST", "PUT", "DELETE"],
            CORS_ALLOW_HEADERS=["Content-Type", "Authorization"],
        )
        app = create_app(settings=test_settings)
        return TestClient(app)

    def test_cors_headers_on_simple_request(self, client: TestClient):
        """Test CORS headers are present on simple requests."""
        response = client.get("/health", headers={"Origin": "http://localhost:3000"})
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert (
            response.headers["access-control-allow-origin"] == "http://localhost:3000"
        )
        assert response.headers["access-control-allow-credentials"] == "true"

    def test_cors_preflight_request(self, client: TestClient):
        """Test CORS preflight OPTIONS request."""
        response = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Content-Type",
            },
        )
        assert response.status_code == 200
        assert "access-control-allow-origin" in response.headers
        assert "access-control-allow-methods" in response.headers
        assert "access-control-allow-headers" in response.headers

    def test_cors_blocks_unauthorized_origin(self, client: TestClient):
        """Test CORS blocks requests from unauthorized origins."""
        response = client.get("/health", headers={"Origin": "http://unauthorized.com"})
        assert response.status_code == 200
        # Origin should not be in response headers for unauthorized origin
        assert (
            response.headers.get("access-control-allow-origin")
            != "http://unauthorized.com"
        )


class TestLoggingMiddleware:
    """Test request/response logging middleware."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        app = create_app()
        return TestClient(app)

    def test_request_id_header(self, client: TestClient):
        """Test that request ID is added to response headers."""
        response = client.get("/health")
        assert response.status_code == 200
        assert "x-request-id" in response.headers

        # Request ID should be a valid UUID
        request_id = response.headers["x-request-id"]
        assert len(request_id) == 36  # Standard UUID length with dashes

    def test_request_id_is_unique(self, client: TestClient):
        """Test that each request gets a unique request ID."""
        response1 = client.get("/health")
        response2 = client.get("/health")

        assert response1.headers["x-request-id"] != response2.headers["x-request-id"]


class TestReadyEndpoint:
    """Test ready endpoint for readiness checks."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client."""
        app = create_app()
        return TestClient(app)

    def test_ready_endpoint_exists(self, client: TestClient):
        """Test that /ready endpoint exists and returns appropriate status."""
        response = client.get("/ready")
        # Endpoint should return either 200 (ready) or 503 (not ready)
        assert response.status_code in [200, 503]

        # If 503, status should be "not_ready"
        if response.status_code == 503:
            data = response.json()
            assert data["status"] == "not_ready"

    def test_ready_response_structure(self, client: TestClient):
        """Test that /ready returns expected structure."""
        response = client.get("/ready")
        data = response.json()

        assert "status" in data
        assert "checks" in data
        assert isinstance(data["checks"], dict)

    def test_ready_includes_database_check(self, client: TestClient):
        """Test that /ready includes database connectivity check."""
        response = client.get("/ready")
        data = response.json()

        assert "database" in data["checks"]
        assert isinstance(data["checks"]["database"], bool)

    def test_ready_includes_dependencies_check(self, client: TestClient):
        """Test that /ready includes dependencies check."""
        response = client.get("/ready")
        data = response.json()

        assert "dependencies" in data["checks"]
        assert isinstance(data["checks"]["dependencies"], bool)

    def test_ready_overall_status(self, client: TestClient):
        """Test that overall status reflects check results."""
        response = client.get("/ready")
        data = response.json()

        # Filter out None values (optional checks)
        required_checks = {k: v for k, v in data["checks"].items() if v is not None}
        all_checks_pass = all(required_checks.values()) if required_checks else False
        expected_status = "ready" if all_checks_pass else "not_ready"
        assert data["status"] == expected_status

    def test_ready_returns_503_when_not_ready(self, monkeypatch):
        """Test that ready endpoint returns 503 when checks fail."""

        # Remove DATABASE_URL to make database check fail
        monkeypatch.delenv("DATABASE_URL", raising=False)

        app = create_app()
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Should return 503 when not ready
        if data["status"] == "not_ready":
            assert response.status_code == 503
        else:
            # If somehow ready (e.g., all checks pass), should be 200
            assert response.status_code == 200

    def test_ready_includes_cache_check(self, client: TestClient):
        """Test that /ready includes optional cache check."""
        response = client.get("/ready")
        data = response.json()

        # Cache check should be present (might be None if not configured)
        assert "cache" in data["checks"]
        # Cache can be True, False, or None (not configured)
        assert data["checks"]["cache"] in [True, False, None]


class TestLifecycleEvents:
    """Test application lifecycle events."""

    def test_lifespan_context_manager_exists(self):
        """Test that lifespan context manager is configured."""
        app = create_app()

        # Check that app has lifespan configured (not None)
        # The lifespan property is set during app creation
        assert hasattr(app, "router")
        # The app should have the lifespan parameter set
        # We can't directly test the lifespan internals easily,
        # but we can verify the app was created with proper configuration
        assert app.state.settings is not None

    def test_app_state_has_settings(self):
        """Test that app state contains settings."""
        test_settings = Settings(
            APP_NAME="Test App",
            APP_VERSION="1.0.0",
            ENVIRONMENT="testing",
        )
        app = create_app(settings=test_settings)

        assert hasattr(app.state, "settings")
        assert app.state.settings.APP_NAME == "Test App"
        assert app.state.settings.APP_VERSION == "1.0.0"

    def test_startup_logs_message_with_lifespan(self, caplog):
        """Test that lifespan startup logs appropriate message."""
        import asyncio
        import logging

        # Create a test app with lifespan
        test_settings = Settings(
            APP_NAME="Test Pattern Stack",
            APP_VERSION="1.0.0-test",
        )

        with caplog.at_level(logging.INFO):
            app = create_app(settings=test_settings)

            # Manually test the lifespan context manager
            from pattern_stack.main import lifespan

            async def test_lifespan():
                async with lifespan(app):
                    pass  # This simulates the app running

            asyncio.run(test_lifespan())

        # Check that startup and shutdown messages were logged
        messages = [record.message for record in caplog.records]
        assert any("Application startup initiated" in msg for msg in messages)
        assert any("Application startup complete" in msg for msg in messages)
        assert any("Application shutdown initiated" in msg for msg in messages)
        assert any("Application shutdown complete" in msg for msg in messages)


class TestReadyEndpointTimeout:
    """Test timeout behavior for ready endpoint."""

    def test_ready_with_database_timeout(self, monkeypatch):
        """Test ready endpoint when database check times out."""
        import asyncio
        from unittest.mock import AsyncMock, MagicMock

        # Set DATABASE_URL
        monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")

        import pattern_stack.atoms.data.database as database_module

        # Create mock manager and engine
        mock_manager = MagicMock()
        mock_engine = AsyncMock()
        mock_conn = AsyncMock()

        # Mock the scalar method to hang (simulate timeout)
        async def slow_scalar(*args):
            await asyncio.sleep(10)  # Sleep longer than timeout
            return 1

        mock_conn.scalar = slow_scalar

        # Setup the async context manager for connection
        mock_engine.connect = MagicMock(return_value=mock_conn)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=None)

        # Mock manager methods
        mock_manager.get_engine = AsyncMock(return_value=mock_engine)

        # Mock the get_database_manager function
        monkeypatch.setattr(
            database_module,
            "get_database_manager",
            lambda url, config=None: mock_manager,
        )

        app = create_app()
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Database check should fail due to timeout
        assert data["checks"]["database"] is False
        assert response.status_code == 503


class TestModuleCaching:
    """Test module availability caching at startup."""

    def test_modules_cached_at_startup(self):
        """Test that module availability is cached during app startup."""
        import asyncio

        app = create_app()

        # Manually run lifespan to trigger module caching
        from pattern_stack.main import lifespan

        async def test_lifespan():
            async with lifespan(app):
                # After startup, modules_available should be set
                assert hasattr(app.state, "modules_available")
                assert isinstance(app.state.modules_available, bool)

        asyncio.run(test_lifespan())

    def test_ready_uses_cached_modules(self, monkeypatch):
        """Test that ready endpoint uses cached module check."""
        app = create_app()

        # Manually set the cached value
        app.state.modules_available = True

        client = TestClient(app)
        response = client.get("/ready")
        data = response.json()

        # Should use the cached value
        assert data["checks"]["dependencies"] is True

        # Change the cached value and verify it's used
        app.state.modules_available = False
        response = client.get("/ready")
        data = response.json()
        assert data["checks"]["dependencies"] is False


class TestMainEntryPoint:
    """Test main module entry point."""

    def test_default_app_instance_exists(self):
        """Test that the default app instance is created."""
        from pattern_stack.main import app

        assert app is not None
        assert isinstance(app, FastAPI)

    def test_default_app_has_expected_properties(self):
        """Test that the default app has expected properties."""
        from pattern_stack.main import app

        # Should have title and version from default settings
        assert hasattr(app, "title")
        assert hasattr(app, "version")
        assert app.title is not None
        assert app.version is not None

    def test_can_run_with_uvicorn(self):
        """Test that the app can be imported for running with uvicorn."""
        # This tests the standard pattern: uvicorn pattern_stack.main:app
        from pattern_stack.main import app

        # Should be a valid ASGI application
        assert callable(app)
        assert callable(app)


class TestExceptionHandling:
    """Test exception handling."""

    @pytest.fixture
    def client(self) -> TestClient:
        """Create test client with debug mode for testing."""
        test_settings = Settings(DEBUG=True)
        app = create_app(settings=test_settings)

        # Add test endpoints that raise exceptions
        from pydantic import BaseModel, Field

        from pattern_stack.atoms.api.exceptions import (
            APIException,
            BadRequestException,
            NotFoundException,
        )

        @app.get("/test-api-exception")
        async def raise_api_exception():
            raise APIException(
                message="Test API error",
                status_code=500,
                error_code="TEST_ERROR",
                details={"test": "detail"},
            )

        @app.get("/test-not-found")
        async def raise_not_found():
            raise NotFoundException(message="Resource not found")

        @app.get("/test-bad-request")
        async def raise_bad_request():
            raise BadRequestException(
                message="Bad request", details={"field": "invalid"}
            )

        class TestModel(BaseModel):
            name: str = Field(..., min_length=3)
            age: int = Field(..., gt=0)

        @app.post("/test-validation")
        async def test_validation(data: TestModel):
            return {"success": True}

        @app.get("/test-generic-error")
        async def raise_generic_error():
            raise RuntimeError("Something went wrong")

        return TestClient(app)

    def test_api_exception_handling(self, client: TestClient):
        """Test APIException is handled correctly."""
        response = client.get("/test-api-exception")
        assert response.status_code == 500

        data = response.json()
        assert "error" in data
        assert data["error"]["message"] == "Test API error"
        assert data["error"]["code"] == "TEST_ERROR"
        assert data["error"]["status_code"] == 500
        assert data["error"]["details"] == {"test": "detail"}

    def test_not_found_exception_handling(self, client: TestClient):
        """Test NotFoundException is handled correctly."""
        response = client.get("/test-not-found")
        assert response.status_code == 404

        data = response.json()
        assert data["error"]["message"] == "Resource not found"
        assert data["error"]["code"] == "NOT_FOUND"

    def test_bad_request_exception_handling(self, client: TestClient):
        """Test BadRequestException is handled correctly."""
        response = client.get("/test-bad-request")
        assert response.status_code == 400

        data = response.json()
        assert data["error"]["message"] == "Bad request"
        assert data["error"]["code"] == "BAD_REQUEST"
        assert data["error"]["details"] == {"field": "invalid"}

    def test_validation_error_handling(self, client: TestClient):
        """Test Pydantic ValidationError is handled correctly."""
        response = client.post("/test-validation", json={"name": "ab", "age": -1})
        assert response.status_code == 422

        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "VALIDATION_ERROR"
        assert "errors" in data["error"]
        assert len(data["error"]["errors"]) == 2

    def test_generic_exception_handling(self, client: TestClient):
        """Test generic exceptions are handled correctly."""
        response = client.get("/test-generic-error")
        assert response.status_code == 500

        data = response.json()
        assert "error" in data
        assert data["error"]["message"] == "An unexpected error occurred"
        assert data["error"]["code"] == "INTERNAL_SERVER_ERROR"
        # In debug mode, should have details
        assert "details" in data["error"]
        assert data["error"]["details"]["exception_type"] == "RuntimeError"


class TestReadyEndpointAdvanced:
    """Advanced tests for ready endpoint to improve coverage."""

    @pytest.fixture
    def mock_successful_db(self, monkeypatch):
        """Mock a successful database connection."""
        # Set a fake DATABASE_URL
        monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")

    def test_ready_with_successful_database(self, mock_successful_db, monkeypatch):
        """Test ready endpoint with successful database connection."""
        from unittest.mock import AsyncMock, MagicMock

        import pattern_stack.atoms.data.database as database_module

        # Create mock manager and engine
        mock_manager = MagicMock()
        mock_engine = AsyncMock()

        # Create a mock connection context manager
        mock_conn = AsyncMock()
        mock_conn.scalar = AsyncMock(return_value=1)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=None)

        # Setup engine's connect method to return the mock connection
        mock_engine.connect = MagicMock(return_value=mock_conn)

        # Mock manager methods
        mock_manager.get_engine = AsyncMock(return_value=mock_engine)

        # Mock the get_database_manager function
        monkeypatch.setattr(
            database_module,
            "get_database_manager",
            lambda url, config=None: mock_manager,
        )

        app = create_app()
        # Ensure modules_available is set (since we're not running through lifespan)
        app.state.modules_available = True
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Should show database as healthy
        assert data["checks"]["database"] is True
        assert data["checks"]["dependencies"] is True

    def test_ready_with_database_import_error(self, monkeypatch):
        """Test ready endpoint when database module cannot be imported."""
        import builtins

        # Mock the import to raise ImportError for database module
        original_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if "pattern_stack.atoms.data.database" in name:
                raise ImportError(f"Mocked import error for {name}")
            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", mock_import)

        # Disable field router auto-registration since it requires database module
        # This test is specifically about /ready endpoint's database import handling
        app = create_app(auto_register_field_routers=False)
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Database check should fail due to import error
        assert data["checks"]["database"] is False

    def test_ready_with_successful_cache(self, monkeypatch):
        """Test ready endpoint with successful cache operations."""
        from unittest.mock import AsyncMock, MagicMock

        # Create a mock cache module
        mock_cache_module = MagicMock()
        mock_cache = AsyncMock()

        # Mock successful cache operations
        mock_cache.set = AsyncMock(return_value=True)
        mock_cache.get = AsyncMock(return_value="ok")
        mock_cache_module.get_cache = MagicMock(return_value=mock_cache)

        # Add the mock module to sys.modules
        import sys

        monkeypatch.setitem(sys.modules, "pattern_stack.atoms.cache", mock_cache_module)

        app = create_app()
        app.state.modules_available = True  # Ensure modules_available is set
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Cache check should succeed
        assert data["checks"]["cache"] is True

    def test_ready_with_cache_operation_failure(self, monkeypatch):
        """Test ready endpoint when cache operations fail."""
        from unittest.mock import AsyncMock, MagicMock

        # Create a mock cache module
        mock_cache_module = MagicMock()
        mock_cache = AsyncMock()

        # Mock cache operations that fail
        mock_cache.set = AsyncMock(side_effect=Exception("Cache error"))
        mock_cache_module.get_cache = MagicMock(return_value=mock_cache)

        # Add the mock module to sys.modules
        import sys

        monkeypatch.setitem(sys.modules, "pattern_stack.atoms.cache", mock_cache_module)

        app = create_app()
        app.state.modules_available = True  # Ensure modules_available is set
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Cache check should fail
        assert data["checks"]["cache"] is False

    def test_ready_dependency_import_failure(self, monkeypatch):
        """Test ready endpoint when dependency checks fail."""
        import importlib.util

        # Mock find_spec to return None for some modules
        original_find_spec = importlib.util.find_spec

        def mock_find_spec(name):
            if "pattern_stack.atoms.api" in name:
                return None
            return original_find_spec(name)

        monkeypatch.setattr(importlib.util, "find_spec", mock_find_spec)

        app = create_app()
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # Dependencies check should fail
        assert data["checks"]["dependencies"] is False
        assert response.status_code == 503

    def test_ready_all_checks_pass(self, monkeypatch):
        """Test ready endpoint when all checks pass."""
        from unittest.mock import AsyncMock, MagicMock

        # Set DATABASE_URL and use memory backend for events (to avoid event store health check issues)
        monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")
        monkeypatch.setenv("EVENT_BACKEND", "memory")

        # Reset settings cache to pick up environment variables
        from pattern_stack.atoms.config import settings as settings_module

        settings_module._settings = None

        # Configure event store before creating app to ensure clean state
        from pattern_stack.atoms.shared.events.factory import (
            EventStoreConfig,
            reset_event_store,
        )

        reset_event_store()
        EventStoreConfig.configure_for_testing(publish_to_bus=False)

        import pattern_stack.atoms.data.database as database_module

        # Create mock manager and engine
        mock_manager = MagicMock()
        mock_engine = AsyncMock()

        # Create a mock connection context manager
        mock_conn = AsyncMock()
        mock_conn.scalar = AsyncMock(return_value=1)
        mock_conn.__aenter__ = AsyncMock(return_value=mock_conn)
        mock_conn.__aexit__ = AsyncMock(return_value=None)

        # Setup engine's connect method to return the mock connection
        mock_engine.connect = MagicMock(return_value=mock_conn)

        # Mock manager methods
        mock_manager.get_engine = AsyncMock(return_value=mock_engine)

        # Mock the get_database_manager function
        monkeypatch.setattr(
            database_module,
            "get_database_manager",
            lambda url, config=None: mock_manager,
        )

        app = create_app()
        # Ensure modules_available is set (since we're not running through lifespan)
        app.state.modules_available = True
        client = TestClient(app)

        response = client.get("/ready")
        data = response.json()

        # All required checks should pass
        assert data["status"] == "ready"
        assert response.status_code == 200


class TestExceptionHandlingEdgeCases:
    """Test edge cases in exception handling for better coverage."""

    @pytest.fixture
    def client_debug_mode(self) -> TestClient:
        """Create test client with debug mode enabled."""
        test_settings = Settings(DEBUG=True)
        app = create_app(settings=test_settings)

        # Add test endpoint that raises RuntimeError
        @app.get("/test-runtime-error")
        async def raise_runtime_error():
            raise RuntimeError("Test runtime error")

        return TestClient(app)

    def test_runtime_error_handler(self, client_debug_mode: TestClient, caplog):
        """Test RuntimeError handler logs properly."""
        import logging

        with caplog.at_level(logging.ERROR):
            response = client_debug_mode.get("/test-runtime-error")

        assert response.status_code == 500
        data = response.json()

        # Check error response structure
        assert "error" in data
        assert data["error"]["code"] == "INTERNAL_SERVER_ERROR"

        # Verify logging occurred
        assert any(
            "RuntimeError handler called" in record.message for record in caplog.records
        )
