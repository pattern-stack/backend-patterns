"""Tests for Pattern Stack database fixtures."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from sqlalchemy.orm import Session
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pattern_stack.testing.fixtures.database import (
    event_loop,
    postgres_container, 
    database_url,
    async_engine,
    shared_async_engine,
    db,
    shared_db,
    sync_engine,
    sync_session,
    app,
    client,
    anyio_backend,
    reset_singletons
)


class TestEventLoopFixture:
    """Test suite for event_loop fixture."""

    def test_event_loop_fixture_creates_loop(self):
        """Test that event_loop fixture creates a proper event loop."""
        # This tests the fixture function directly
        loop_generator = event_loop()
        loop = next(loop_generator)
        
        assert asyncio.iscoroutinefunction(loop.create_task).__self__ is not None
        
        # Clean up
        try:
            next(loop_generator)
        except StopIteration:
            pass  # Expected for generator cleanup


class TestPostgresContainerFixture:
    """Test suite for postgres_container fixture."""

    @patch('pattern_stack.testing.fixtures.database.PostgresContainer')
    @patch('time.sleep')
    def test_postgres_container_fixture_configuration(self, mock_sleep, mock_postgres_class):
        """Test postgres_container fixture creates container with correct config."""
        mock_container = MagicMock()
        mock_postgres_class.return_value = mock_container
        
        # Test the fixture
        container_generator = postgres_container()
        container = next(container_generator)
        
        # Verify container was created with correct parameters
        mock_postgres_class.assert_called_once_with(
            image="postgres:15-alpine",
            username="test_user",
            password="test_pass",
            dbname="test_db",
            driver="asyncpg",
        )
        
        # Verify container was started
        mock_container.start.assert_called_once()
        
        # Verify sleep was called (waiting for container)
        mock_sleep.assert_called_once_with(2)
        
        assert container is mock_container
        
        # Test cleanup
        try:
            next(container_generator)
        except StopIteration:
            pass
        
        # Verify container was stopped
        mock_container.stop.assert_called_once()


class TestDatabaseUrlFixture:
    """Test suite for database_url fixture."""

    def test_database_url_converts_psycopg2_to_asyncpg(self):
        """Test that database_url fixture converts driver correctly."""
        mock_container = MagicMock()
        mock_container.get_connection_url.return_value = "postgresql+psycopg2://user:pass@host:5432/db"
        
        result = database_url(mock_container)
        
        assert result == "postgresql+asyncpg://user:pass@host:5432/db"
        mock_container.get_connection_url.assert_called_once()


class TestAsyncEngineFixture:
    """Test suite for async_engine fixture."""

    @pytest.mark.asyncio
    @patch('pattern_stack.testing.fixtures.database.create_async_engine')
    async def test_async_engine_fixture_creates_tables(self, mock_create_engine):
        """Test that async_engine fixture creates and drops tables."""
        mock_engine = AsyncMock()
        mock_conn = AsyncMock()
        mock_create_engine.return_value = mock_engine
        mock_engine.begin.return_value.__aenter__.return_value = mock_conn
        mock_engine.begin.return_value.__aexit__.return_value = None
        
        test_url = "postgresql+asyncpg://test:test@localhost:5432/test"
        
        # Test the fixture
        engine_generator = async_engine(test_url)
        engine = await engine_generator.__anext__()
        
        # Verify engine was created with correct parameters
        mock_create_engine.assert_called_once_with(
            test_url,
            poolclass=None,  # NullPool import would be mocked too
            echo=False,
        )
        
        # Verify tables were created
        assert mock_conn.run_sync.call_count >= 1
        
        assert engine is mock_engine
        
        # Test cleanup
        try:
            await engine_generator.__anext__()
        except StopAsyncIteration:
            pass
        
        # Verify engine disposal and table cleanup
        mock_engine.dispose.assert_called_once()

    @pytest.mark.asyncio
    @patch('pattern_stack.testing.fixtures.database.create_async_engine')
    async def test_shared_async_engine_fixture_module_scope(self, mock_create_engine):
        """Test that shared_async_engine fixture works with module scope."""
        mock_engine = AsyncMock()
        mock_conn = AsyncMock()
        mock_create_engine.return_value = mock_engine
        mock_engine.begin.return_value.__aenter__.return_value = mock_conn
        mock_engine.begin.return_value.__aexit__.return_value = None
        
        test_url = "postgresql+asyncpg://test:test@localhost:5432/test"
        
        # Test the fixture
        engine_generator = shared_async_engine(test_url)
        engine = await engine_generator.__anext__()
        
        # Verify engine was created
        mock_create_engine.assert_called_once()
        assert engine is mock_engine
        
        # Test cleanup
        try:
            await engine_generator.__anext__()
        except StopAsyncIteration:
            pass
        
        # Verify cleanup
        mock_engine.dispose.assert_called_once()


class TestDatabaseSessionFixtures:
    """Test suite for database session fixtures."""

    @pytest.mark.asyncio
    @patch('pattern_stack.testing.fixtures.database.sessionmaker')
    async def test_db_fixture_function_scope(self, mock_sessionmaker):
        """Test that db fixture provides function-scoped session."""
        mock_engine = AsyncMock()
        mock_session_class = AsyncMock()
        mock_session = AsyncMock(spec=AsyncSession)
        
        mock_sessionmaker.return_value = mock_session_class
        mock_session_class.return_value.__aenter__.return_value = mock_session
        mock_session_class.return_value.__aexit__.return_value = None
        
        # Test the fixture
        session_generator = db(mock_engine)
        session = await session_generator.__anext__()
        
        # Verify sessionmaker was called with correct parameters
        mock_sessionmaker.assert_called_once_with(
            mock_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        
        assert session is mock_session
        
        # Test cleanup
        try:
            await session_generator.__anext__()
        except StopAsyncIteration:
            pass
        
        # Verify rollback was called
        mock_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    @patch('pattern_stack.testing.fixtures.database.sessionmaker')
    async def test_shared_db_fixture_module_scope(self, mock_sessionmaker):
        """Test that shared_db fixture provides module-scoped session."""
        mock_engine = AsyncMock()
        mock_session_class = AsyncMock()
        mock_session = AsyncMock(spec=AsyncSession)
        
        mock_sessionmaker.return_value = mock_session_class
        mock_session_class.return_value.__aenter__.return_value = mock_session
        mock_session_class.return_value.__aexit__.return_value = None
        
        # Test the fixture
        session_generator = shared_db(mock_engine)
        session = await session_generator.__anext__()
        
        # Verify sessionmaker configuration
        mock_sessionmaker.assert_called_once_with(
            mock_engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
            autocommit=False,
        )
        
        assert session is mock_session
        
        # Test cleanup
        try:
            await session_generator.__anext__()
        except StopAsyncIteration:
            pass
        
        # Verify rollback was called
        mock_session.rollback.assert_called_once()


class TestSyncFixtures:
    """Test suite for sync database fixtures."""

    @patch('pattern_stack.testing.fixtures.database.create_engine')
    def test_sync_engine_fixture_converts_url(self, mock_create_engine):
        """Test that sync_engine fixture converts async URL to sync."""
        mock_engine = MagicMock()
        mock_create_engine.return_value = mock_engine
        
        test_url = "postgresql+asyncpg://test:test@localhost:5432/test"
        expected_sync_url = "postgresql://test:test@localhost:5432/test"
        
        # Test the fixture
        engine_generator = sync_engine(test_url)
        engine = next(engine_generator)
        
        # Verify engine was created with sync URL
        mock_create_engine.assert_called_once_with(
            expected_sync_url,
            poolclass=None,  # NullPool would be mocked
            echo=False,
        )
        
        assert engine is mock_engine
        
        # Test cleanup
        try:
            next(engine_generator)
        except StopIteration:
            pass
        
        # Verify disposal
        mock_engine.dispose.assert_called_once()

    @patch('pattern_stack.testing.fixtures.database.sessionmaker')
    def test_sync_session_fixture(self, mock_sessionmaker):
        """Test that sync_session fixture creates sync session."""
        mock_async_engine = AsyncMock()
        mock_sync_engine = MagicMock()
        mock_session_class = MagicMock()
        mock_session = MagicMock(spec=Session)
        
        mock_sessionmaker.return_value = mock_session_class
        mock_session_class.return_value = mock_session
        
        # Test the fixture  
        session_generator = sync_session(mock_async_engine, mock_sync_engine)
        session = next(session_generator)
        
        # Verify sessionmaker was called with sync engine
        mock_sessionmaker.assert_called_once_with(
            bind=mock_sync_engine, expire_on_commit=False
        )
        
        assert session is mock_session
        
        # Test cleanup
        try:
            next(session_generator)
        except StopIteration:
            pass
        
        # Verify session cleanup
        mock_session.rollback.assert_called_once()
        mock_session.close.assert_called_once()


class TestAppAndClientFixtures:
    """Test suite for app and client fixtures."""

    @patch('pattern_stack.testing.fixtures.database.main_app')
    def test_app_fixture_overrides_dependency(self, mock_main_app):
        """Test that app fixture overrides get_db dependency."""
        mock_app = MagicMock(spec=FastAPI)
        mock_main_app.return_value = mock_app
        mock_app.dependency_overrides = {}
        
        mock_db_session = AsyncMock(spec=AsyncSession)
        
        # Test the fixture
        app_generator = app(mock_db_session)
        test_app = next(app_generator)
        
        # Verify app is returned
        assert test_app is mock_app
        
        # Verify dependency override was set
        from pattern_stack.atoms.data.session import get_db
        assert get_db in mock_app.dependency_overrides
        
        # Test cleanup
        try:
            next(app_generator)
        except StopIteration:
            pass
        
        # Verify overrides were cleared
        mock_app.dependency_overrides.clear.assert_called_once()

    @patch('pattern_stack.testing.fixtures.database.TestClient')
    def test_client_fixture_creates_test_client(self, mock_test_client_class):
        """Test that client fixture creates TestClient."""
        mock_app = MagicMock(spec=FastAPI)
        mock_client = MagicMock(spec=TestClient)
        mock_test_client_class.return_value = mock_client
        
        result = client(mock_app)
        
        # Verify TestClient was created with app
        mock_test_client_class.assert_called_once_with(mock_app)
        assert result is mock_client


class TestUtilityFixtures:
    """Test suite for utility fixtures."""

    def test_anyio_backend_returns_asyncio(self):
        """Test that anyio_backend fixture returns 'asyncio'."""
        result = anyio_backend()
        assert result == "asyncio"

    @patch('pattern_stack.atoms.data.database._db_engine')
    def test_reset_singletons_clears_engine(self, mock_db_engine):
        """Test that reset_singletons fixture clears database engine."""
        # Set up mock engine with _engine attribute
        mock_db_engine._engine = MagicMock()
        
        # Test the fixture
        reset_generator = reset_singletons()
        next(reset_generator)
        
        # Verify engine was cleared
        assert mock_db_engine._engine is None
        
        # Test cleanup
        mock_db_engine._engine = MagicMock()  # Set again
        try:
            next(reset_generator)
        except StopIteration:
            pass
        
        # Verify engine was cleared again
        assert mock_db_engine._engine is None

    @patch('pattern_stack.atoms.data.database._db_engine')
    def test_reset_singletons_handles_missing_engine(self, mock_db_engine):
        """Test that reset_singletons handles missing _engine attribute."""
        # Remove _engine attribute
        if hasattr(mock_db_engine, '_engine'):
            delattr(mock_db_engine, '_engine')
        
        # Test the fixture - should not raise
        reset_generator = reset_singletons()
        next(reset_generator)
        
        # Test cleanup
        try:
            next(reset_generator)
        except StopIteration:
            pass