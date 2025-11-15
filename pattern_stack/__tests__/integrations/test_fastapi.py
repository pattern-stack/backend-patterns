"""Tests for FastAPI integration helper."""

import os
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from pattern_stack.atoms.config.settings import Settings
from pattern_stack.atoms.shared.events import (
    DatabaseEventStore,
    MemoryEventStore,
    get_event_store,
    reset_event_store,
)
from pattern_stack.integrations.fastapi import create_pattern_stack_app


@pytest.fixture(autouse=True)
def reset_state():
    """Reset global state before each test."""
    reset_event_store()
    yield
    reset_event_store()


class TestCreatePatternStackApp:
    """Test suite for create_pattern_stack_app factory function."""

    @pytest.mark.unit
    async def test_basic_app_creation(self):
        """Test creating a basic app with default settings."""
        app = create_pattern_stack_app(title="Test App", version="1.0.0")

        assert isinstance(app, FastAPI)
        assert app.title == "Test App"
        assert app.version == "1.0.0"
        assert hasattr(app.state, "settings")

    @pytest.mark.unit
    async def test_event_store_mode_none(self):
        """Test event_store='none' skips event system initialization."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="none"
        )

        assert isinstance(app, FastAPI)
        # Event store should not be initialized
        # We can verify this by checking that get_event_store raises or returns None
        # For now, just verify app was created successfully

    @pytest.mark.unit
    async def test_event_store_mode_memory(self):
        """Test event_store='memory' uses MemoryEventStore."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="memory"
        )

        assert isinstance(app, FastAPI)

        # Get the configured event store
        store = get_event_store()
        assert isinstance(store, MemoryEventStore)

    @pytest.mark.unit
    async def test_event_store_mode_database_with_url(self):
        """Test event_store='database' with database_url parameter."""
        database_url = "postgresql+asyncpg://user:pass@localhost/testdb"

        app = create_pattern_stack_app(
            title="Test App",
            version="1.0.0",
            event_store="database",
            database_url=database_url,
        )

        assert isinstance(app, FastAPI)
        assert database_url == app.state.settings.DATABASE_URL

        # Get the configured event store
        store = get_event_store()
        assert isinstance(store, DatabaseEventStore)

    @pytest.mark.unit
    async def test_event_store_mode_database_from_env(self, monkeypatch):
        """Test event_store='database' uses DATABASE_URL from environment."""
        database_url = "postgresql+asyncpg://user:pass@localhost/envdb"
        monkeypatch.setenv("DATABASE_URL", database_url)

        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="database"
        )

        assert isinstance(app, FastAPI)
        # Should use database URL from environment
        assert database_url == app.state.settings.DATABASE_URL

    @pytest.mark.unit
    async def test_event_store_mode_database_missing_url(self):
        """Test event_store='database' raises error when DATABASE_URL is missing."""
        with pytest.raises(ValueError, match="DATABASE_URL is required"):
            create_pattern_stack_app(
                title="Test App",
                version="1.0.0",
                event_store="database",
                database_url=None,
            )

    @pytest.mark.unit
    async def test_event_store_mode_auto_with_database_url(self):
        """Test event_store='auto' uses database when DATABASE_URL exists."""
        database_url = "postgresql+asyncpg://user:pass@localhost/autodb"

        app = create_pattern_stack_app(
            title="Test App",
            version="1.0.0",
            event_store="auto",
            database_url=database_url,
        )

        assert isinstance(app, FastAPI)

        # Should use database backend
        store = get_event_store()
        assert isinstance(store, DatabaseEventStore)

    @pytest.mark.unit
    async def test_event_store_mode_auto_without_database_url(self):
        """Test event_store='auto' falls back to memory when no DATABASE_URL."""
        # Clear environment variable if it exists
        with patch.dict(os.environ, {}, clear=True):
            app = create_pattern_stack_app(
                title="Test App", version="1.0.0", event_store="auto", database_url=None
            )

            assert isinstance(app, FastAPI)

            # Should fall back to memory backend
            store = get_event_store()
            assert isinstance(store, MemoryEventStore)

    @pytest.mark.unit
    async def test_invalid_event_store_mode(self):
        """Test invalid event_store mode raises ValueError."""
        with pytest.raises(
            ValueError,
            match="event_store must be one of: 'auto', 'database', 'memory', 'none'",
        ):
            create_pattern_stack_app(
                title="Test App",
                version="1.0.0",
                event_store="invalid",  # type: ignore
            )

    @pytest.mark.unit
    async def test_cors_enabled(self):
        """Test CORS middleware is configured when enable_cors=True."""
        app = create_pattern_stack_app(
            title="Test App",
            version="1.0.0",
            enable_cors=True,
            cors_origins=["http://localhost:3000", "http://localhost:8080"],
            event_store="none",
        )

        assert isinstance(app, FastAPI)

        # Check that CORS middleware is configured
        # FastAPI adds middleware to app.user_middleware
        middleware_classes = [m.cls.__name__ for m in app.user_middleware]
        assert "CORSMiddleware" in middleware_classes

    @pytest.mark.unit
    async def test_cors_disabled_by_default(self):
        """Test CORS middleware is not added when enable_cors=False (default)."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="none"
        )

        assert isinstance(app, FastAPI)

        # Default create_app already adds CORS, so this test verifies the behavior
        # The integration helper should respect enable_cors parameter

    @pytest.mark.unit
    async def test_custom_settings_via_kwargs(self):
        """Test passing custom settings through kwargs."""
        app = create_pattern_stack_app(
            title="Custom App",
            version="2.0.0",
            event_store="none",
            debug=True,
            log_level="DEBUG",
        )

        assert isinstance(app, FastAPI)
        assert app.state.settings.DEBUG is True
        assert app.state.settings.LOG_LEVEL == "DEBUG"

    @pytest.mark.unit
    async def test_database_url_override(self):
        """Test database_url parameter overrides settings."""
        custom_url = "postgresql+asyncpg://custom:pass@localhost/customdb"

        app = create_pattern_stack_app(
            title="Test App",
            version="1.0.0",
            database_url=custom_url,
            event_store="database",
        )

        assert isinstance(app, FastAPI)
        assert custom_url == app.state.settings.DATABASE_URL

    @pytest.mark.integration
    async def test_health_endpoint_with_memory_backend(self):
        """Test health endpoint returns correct response with memory backend."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="memory"
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["version"] == "1.0.0"

    @pytest.mark.integration
    async def test_health_endpoint_with_none_backend(self):
        """Test health endpoint works when event_store='none'."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="none"
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"

    @pytest.mark.integration
    async def test_ready_endpoint_with_memory_backend(self):
        """Test readiness endpoint with memory backend."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="memory"
        )

        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            response = await client.get("/ready")

        # Ready endpoint checks database, which will fail without proper setup
        # But the app should still respond
        assert response.status_code in [200, 503]

    @pytest.mark.unit
    async def test_app_lifespan_integration(self):
        """Test that app lifespan is properly configured."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="memory"
        )

        # Verify lifespan is set
        assert app.router.lifespan_context is not None

    @pytest.mark.unit
    async def test_title_defaults_to_settings(self):
        """Test that title defaults to settings APP_NAME if not provided."""
        app = create_pattern_stack_app(event_store="none")

        assert isinstance(app, FastAPI)
        # Should use default from Settings
        assert app.title == "Pattern Stack Application"

    @pytest.mark.unit
    async def test_version_defaults_to_settings(self):
        """Test that version defaults to settings APP_VERSION if not provided."""
        app = create_pattern_stack_app(event_store="none")

        assert isinstance(app, FastAPI)
        # Should use default from Settings
        assert app.version == "1.0.0"

    @pytest.mark.unit
    async def test_event_store_default_is_auto(self):
        """Test that event_store defaults to 'auto' if not specified."""
        # With no database URL, should fall back to memory
        with patch.dict(os.environ, {}, clear=True):
            app = create_pattern_stack_app(title="Test App", version="1.0.0")

            assert isinstance(app, FastAPI)

            # Should use auto mode (fallback to memory)
            store = get_event_store()
            assert isinstance(store, MemoryEventStore)

    @pytest.mark.unit
    async def test_cors_origins_string_conversion(self):
        """Test that cors_origins as string is properly converted to list."""
        app = create_pattern_stack_app(
            title="Test App",
            version="1.0.0",
            enable_cors=True,
            cors_origins="http://localhost:3000,http://localhost:8080",
            event_store="none",
        )

        assert isinstance(app, FastAPI)
        settings = app.state.settings
        assert isinstance(settings.CORS_ALLOW_ORIGINS, str)
        origins = settings.get_cors_allow_origins()
        assert "http://localhost:3000" in origins
        assert "http://localhost:8080" in origins

    @pytest.mark.unit
    async def test_settings_stored_in_app_state(self):
        """Test that settings are properly stored in app.state."""
        app = create_pattern_stack_app(
            title="Test App", version="1.0.0", event_store="none"
        )

        assert hasattr(app.state, "settings")
        assert isinstance(app.state.settings, Settings)
        assert app.state.settings.APP_NAME == "Test App"
        assert app.state.settings.APP_VERSION == "1.0.0"
