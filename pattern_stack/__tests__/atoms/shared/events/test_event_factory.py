"""Tests for event factory configuration and health checks."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    get_event_store,
    get_event_store_health,
    reset_event_store,
)


@pytest.fixture(autouse=True)
def reset_store():
    """Reset event store before each test."""
    reset_event_store()
    yield
    reset_event_store()


class TestEventStoreConfigValidation:
    """Test EventStoreConfig.validate() method."""

    @pytest.mark.asyncio
    async def test_validate_memory_backend_success(self):
        """Test successful validation of memory backend."""
        with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = 10000
            mock_settings.return_value = settings

            # Should not raise any exceptions
            result = await EventStoreConfig.validate()

            assert result is True

    @pytest.mark.asyncio
    async def test_validate_database_backend_success(self):
        """Test successful validation of database backend."""
        with (
            patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings,
            patch("pattern_stack.atoms.data.session.get_db") as mock_get_db,
        ):
            settings = MagicMock()
            settings.EVENT_BACKEND = "database"
            settings.EVENT_PUBLISH_TO_BUS = True
            settings.DATABASE_URL = "postgresql://test:test@localhost/testdb"
            mock_settings.return_value = settings

            # Mock successful database connection
            async def mock_db_gen():
                yield AsyncMock()

            mock_get_db.return_value = mock_db_gen()

            # Should not raise any exceptions
            result = await EventStoreConfig.validate()

            assert result is True

    @pytest.mark.asyncio
    async def test_validate_unknown_backend_error(self):
        """Test validation fails for unknown backend."""
        with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "invalid_backend"
            mock_settings.return_value = settings

            with pytest.raises(ValueError, match="Unknown event backend"):
                await EventStoreConfig.validate()

    @pytest.mark.asyncio
    async def test_validate_redis_not_implemented_error(self):
        """Test validation fails for Redis backend (not yet implemented)."""
        with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "redis"
            mock_settings.return_value = settings

            with pytest.raises(NotImplementedError, match="Redis backend is not yet"):
                await EventStoreConfig.validate()


class TestFactoryLogging:
    """Test enhanced logging in factory methods."""

    def test_get_event_store_logs_backend_initialization(self, caplog):
        """Test that get_event_store logs backend initialization."""
        with (
            patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings,
            patch("pattern_stack.atoms.data.session.get_db"),
        ):
            settings = MagicMock()
            settings.EVENT_BACKEND = "database"
            settings.EVENT_PUBLISH_TO_BUS = True
            settings.DATABASE_URL = "postgresql://test:test@localhost/testdb"
            mock_settings.return_value = settings

            reset_event_store()
            get_event_store()  # Initialize the store to trigger logging

            # Check that initialization was logged
            assert any(
                "Initializing event store" in record.message
                for record in caplog.records
            )
            assert any("database" in record.message for record in caplog.records)

    def test_get_event_store_warns_on_unknown_backend(self, caplog):
        """Test that get_event_store raises error with clear message for unknown backend."""
        with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "unknown_backend"
            mock_settings.return_value = settings

            reset_event_store()

            with pytest.raises(ValueError) as exc_info:
                get_event_store()

            # Check error message is informative
            assert "Unknown event backend: unknown_backend" in str(exc_info.value)
            assert "Valid options are" in str(exc_info.value)


class TestEventStoreHealth:
    """Test event store health check functionality."""

    @pytest.mark.asyncio
    async def test_get_event_store_health_memory_backend(self):
        """Test health check for memory backend."""
        with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
            settings = MagicMock()
            settings.EVENT_BACKEND = "memory"
            settings.EVENT_MEMORY_MAX_EVENTS = 10000
            mock_settings.return_value = settings

            reset_event_store()
            health = await get_event_store_health()

            assert health["status"] == "healthy"
            assert health["backend"] == "memory"
            assert "event_count" in health

    @pytest.mark.asyncio
    async def test_get_event_store_health_database_backend(self):
        """Test health check for database backend."""
        with (
            patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings,
            patch("pattern_stack.atoms.data.session.get_db") as mock_get_db,
        ):
            settings = MagicMock()
            settings.EVENT_BACKEND = "database"
            settings.EVENT_PUBLISH_TO_BUS = True
            settings.DATABASE_URL = "postgresql://test:test@localhost/testdb"
            mock_settings.return_value = settings

            # Mock database session
            mock_session = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalar_one.return_value = 42
            mock_session.execute = AsyncMock(return_value=mock_result)

            async def mock_db_gen():
                yield mock_session

            mock_get_db.return_value = mock_db_gen()

            reset_event_store()
            health = await get_event_store_health()

            assert health["status"] == "healthy"
            assert health["backend"] == "database"
            assert health["event_count"] == 42
            assert health["connected"] is True

    @pytest.mark.asyncio
    async def test_get_event_store_health_database_connection_failure(self):
        """Test health check handles database connection failures gracefully."""
        with (
            patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings,
            patch("pattern_stack.atoms.data.session.get_db") as mock_get_db,
        ):
            settings = MagicMock()
            settings.EVENT_BACKEND = "database"
            settings.EVENT_PUBLISH_TO_BUS = True
            settings.DATABASE_URL = "postgresql://test:test@localhost/testdb"
            mock_settings.return_value = settings

            # Mock database connection failure
            async def mock_db_gen():
                raise ConnectionError("Database connection failed")
                yield  # pragma: no cover

            mock_get_db.return_value = mock_db_gen()

            reset_event_store()
            health = await get_event_store_health()

            assert health["status"] == "unhealthy"
            assert health["backend"] == "database"
            assert "error" in health
            assert health["connected"] is False
