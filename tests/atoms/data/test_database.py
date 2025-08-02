"""Tests for database engine and connection setup."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncEngine

from pattern_stack.atoms.data.database import (
    DatabaseEngine,
    get_engine,
    setup_database,
    shutdown_database,
)


@pytest.fixture
def mock_settings():
    """Mock settings for testing."""
    with patch("pattern_stack.atoms.data.database.get_settings") as mock_get_settings:
        mock_settings_obj = MagicMock()
        mock_settings_obj.DATABASE_URL = "postgresql+asyncpg://test:test@localhost/test"
        mock_settings_obj.DATABASE_POOL_SIZE = 5
        mock_settings_obj.DATABASE_MAX_OVERFLOW = 10
        mock_settings_obj.DATABASE_ECHO = False
        mock_settings_obj.DEBUG = False
        mock_get_settings.return_value = mock_settings_obj
        yield mock_settings_obj


@pytest.mark.unit
class TestDatabaseEngine:
    """Test DatabaseEngine class."""

    async def test_create_engine(self, mock_settings):
        """Test engine creation."""
        db_engine = DatabaseEngine()
        engine = db_engine.create_engine()

        assert isinstance(engine, AsyncEngine)
        assert engine.pool.size() == 5
        assert engine.pool.overflow() == -5  # Starts at negative max_overflow

    async def test_create_engine_singleton(self, mock_settings):
        """Test that create_engine returns the same instance."""
        db_engine = DatabaseEngine()
        engine1 = db_engine.create_engine()
        engine2 = db_engine.create_engine()

        assert engine1 is engine2

    async def test_connect_with_retry_success(self, mock_settings):
        """Test successful connection."""
        db_engine = DatabaseEngine()

        with patch.object(db_engine, "create_engine") as mock_create:
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            # Create async context manager mock
            mock_conn = AsyncMock()
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_engine.connect.return_value = mock_ctx

            await db_engine.connect_with_retry()

            # Check that execute was called with a SELECT 1 query
            mock_conn.execute.assert_called_once()
            args = mock_conn.execute.call_args[0]
            assert len(args) == 1
            assert str(args[0]) == "SELECT 1"

    async def test_connect_with_retry_failure_then_success(self, mock_settings):
        """Test connection retry on failure."""
        db_engine = DatabaseEngine()
        db_engine._retry_delay = 0.01  # Speed up test

        with patch.object(db_engine, "create_engine") as mock_create:
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            # First call fails, second succeeds
            mock_conn = AsyncMock()

            # Create two context managers - one that fails, one that succeeds
            mock_ctx_fail = AsyncMock()
            mock_ctx_fail.__aenter__.side_effect = Exception("Connection failed")

            mock_ctx_success = AsyncMock()
            mock_ctx_success.__aenter__.return_value = mock_conn
            mock_ctx_success.__aexit__.return_value = None

            mock_engine.connect.side_effect = [mock_ctx_fail, mock_ctx_success]

            await db_engine.connect_with_retry()

            assert mock_engine.connect.call_count == 2

    async def test_connect_with_retry_all_failures(self, mock_settings):
        """Test connection retry exhaustion."""
        db_engine = DatabaseEngine()
        db_engine._retry_delay = 0.01  # Speed up test
        db_engine._connection_retries = 2

        with patch.object(db_engine, "create_engine") as mock_create:
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            # Create context manager mocks that fail
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.side_effect = Exception("Connection failed")
            mock_ctx.__aexit__.return_value = None
            mock_engine.connect.return_value = mock_ctx

            with pytest.raises(Exception, match="Connection failed"):
                await db_engine.connect_with_retry()

            assert mock_engine.connect.call_count == 2

    async def test_dispose(self, mock_settings):
        """Test engine disposal."""
        db_engine = DatabaseEngine()

        # Manually set the engine to test disposal
        mock_engine = MagicMock()
        mock_engine.dispose = AsyncMock()
        db_engine._engine = mock_engine

        # Now dispose
        await db_engine.dispose()

        mock_engine.dispose.assert_called_once()
        assert db_engine._engine is None

    async def test_lifespan_context_manager(self, mock_settings):
        """Test lifespan context manager."""
        db_engine = DatabaseEngine()

        with (
            patch.object(
                db_engine, "connect_with_retry", new_callable=AsyncMock
            ) as mock_connect,
            patch.object(db_engine, "dispose", new_callable=AsyncMock) as mock_dispose,
            patch.object(db_engine, "create_engine") as mock_create,
        ):
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            async with db_engine.lifespan() as engine:
                assert engine is mock_engine

            mock_connect.assert_called_once()
            mock_dispose.assert_called_once()

    async def test_health_check_success(self, mock_settings):
        """Test successful health check."""
        db_engine = DatabaseEngine()

        with patch.object(db_engine, "create_engine") as mock_create:
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            # Mock successful connection
            mock_conn = AsyncMock()
            mock_ctx = AsyncMock()
            mock_ctx.__aenter__.return_value = mock_conn
            mock_ctx.__aexit__.return_value = None
            mock_engine.connect.return_value = mock_ctx

            result = await db_engine.health_check()

            assert result is True
            mock_conn.execute.assert_called_once()

    async def test_health_check_failure(self, mock_settings):
        """Test failed health check."""
        db_engine = DatabaseEngine()

        with patch.object(db_engine, "create_engine") as mock_create:
            mock_engine = MagicMock()
            mock_create.return_value = mock_engine

            # Mock connection failure
            mock_engine.connect.side_effect = Exception("Connection failed")

            result = await db_engine.health_check()

            assert result is False


@pytest.mark.unit
class TestModuleFunctions:
    """Test module-level functions."""

    def test_get_engine(self, mock_settings):
        """Test get_engine function."""
        engine = get_engine()
        assert isinstance(engine, AsyncEngine)

    async def test_setup_database(self, mock_settings):
        """Test setup_database function."""
        with patch(
            "pattern_stack.atoms.data.database._db_engine.connect_with_retry",
            new_callable=AsyncMock,
        ) as mock_connect:
            await setup_database()
            mock_connect.assert_called_once()

    async def test_shutdown_database(self, mock_settings):
        """Test shutdown_database function."""
        with patch(
            "pattern_stack.atoms.data.database._db_engine.dispose", new_callable=AsyncMock
        ) as mock_dispose:
            await shutdown_database()
            mock_dispose.assert_called_once()

    async def test_check_database_health(self, mock_settings):
        """Test check_database_health function."""
        with patch(
            "pattern_stack.atoms.data.database._db_engine.health_check", new_callable=AsyncMock
        ) as mock_health_check:
            mock_health_check.return_value = True

            from pattern_stack.atoms.data.database import check_database_health

            result = await check_database_health()

            assert result is True
            mock_health_check.assert_called_once()
