"""Tests for database session management."""

import asyncio
import contextlib
from collections.abc import AsyncGenerator
from typing import Any, cast
from unittest.mock import AsyncMock, Mock, patch

import pytest
import pytest_asyncio
from sqlalchemy import Integer, String, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base, DatabaseConfig, DatabaseManager
from pattern_stack.atoms.data.session import (
    AsyncSessionManager,
    SessionConfig,
    TransactionManager,
    get_db,
    get_db_read,
    get_db_write,
    get_session_manager,
    session_dependency,
)


class TestSessionConfig:
    """Test session configuration class."""

    def test_default_config(self) -> None:
        """Test default session configuration values."""
        config = SessionConfig()

        assert config.autoflush is True
        assert config.autocommit is False
        assert config.expire_on_commit is False
        assert config.isolation_level is None

    def test_custom_config(self) -> None:
        """Test custom session configuration."""
        config = SessionConfig(
            autoflush=False,
            autocommit=True,
            expire_on_commit=True,
            isolation_level="READ_COMMITTED",
        )

        assert config.autoflush is False
        assert config.autocommit is True
        assert config.expire_on_commit is True
        assert config.isolation_level == "READ_COMMITTED"

    def test_to_sessionmaker_kwargs(self) -> None:
        """Test conversion to sessionmaker kwargs."""
        config = SessionConfig(
            autoflush=False,
            autocommit=True,
            expire_on_commit=True,
        )

        kwargs = config.to_sessionmaker_kwargs()

        assert kwargs["autoflush"] is False
        assert kwargs["autocommit"] is True
        assert kwargs["expire_on_commit"] is True
        assert "isolation_level" not in kwargs  # None values excluded


class TestAsyncSessionManager:
    """Test async session manager functionality."""

    @pytest_asyncio.fixture
    async def mock_engine(self) -> AsyncGenerator[AsyncEngine, None]:
        """Create a mock async engine for testing."""
        engine = Mock(spec=AsyncEngine)
        yield engine

    @pytest_asyncio.fixture
    async def session_manager(
        self, mock_engine: AsyncEngine
    ) -> AsyncGenerator[AsyncSessionManager, None]:
        """Create a session manager for testing."""
        config = SessionConfig(autoflush=False)
        manager = AsyncSessionManager(mock_engine, config)
        yield manager

    def test_session_manager_creation(self, mock_engine: AsyncEngine) -> None:
        """Test creating a session manager."""
        config = SessionConfig(autoflush=False)
        manager = AsyncSessionManager(mock_engine, config)

        assert manager.engine == mock_engine
        assert manager.config == config

    async def test_get_session(self, session_manager: AsyncSessionManager) -> None:
        """Test getting a session from the manager."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session_ctx = AsyncMock()
        mock_session_ctx.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session_ctx.__aexit__ = AsyncMock(return_value=None)

        # Mock the _session_maker directly on the manager instance
        mock_session_maker = Mock()
        mock_session_maker.return_value = mock_session_ctx
        session_manager._session_maker = mock_session_maker

        async with session_manager.get_session() as session:
            assert session == mock_session

    async def test_session_context_manager(
        self, session_manager: AsyncSessionManager
    ) -> None:
        """Test session manager as context manager."""
        mock_session = AsyncMock(spec=AsyncSession)
        mock_session_ctx = AsyncMock()
        mock_session_ctx.__aenter__ = AsyncMock(return_value=mock_session)
        mock_session_ctx.__aexit__ = AsyncMock(return_value=None)

        # Mock the _session_maker directly on the manager instance
        mock_session_maker = Mock()
        mock_session_maker.return_value = mock_session_ctx
        session_manager._session_maker = mock_session_maker

        async with session_manager as manager, manager.get_session() as session:
            assert session == mock_session

    def test_session_manager_close(self, session_manager: AsyncSessionManager) -> None:
        """Test session manager close method."""
        # Should not raise any errors
        session_manager.close()
        assert True


class TestTransactionManager:
    """Test transaction management functionality."""

    @pytest_asyncio.fixture
    async def mock_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Create a mock async session for testing."""
        session = AsyncMock(spec=AsyncSession)
        session.commit = AsyncMock()
        session.rollback = AsyncMock()
        session.close = AsyncMock()
        yield session

    @pytest_asyncio.fixture
    async def transaction_manager(
        self, mock_session: AsyncSession
    ) -> AsyncGenerator[TransactionManager, None]:
        """Create a transaction manager for testing."""
        manager = TransactionManager(mock_session)
        yield manager

    async def test_transaction_success(
        self, transaction_manager: TransactionManager, mock_session: AsyncSession
    ) -> None:
        """Test successful transaction commits."""
        async with transaction_manager:
            # Simulate some work
            pass

        cast("AsyncMock", mock_session.commit).assert_called_once()
        cast("AsyncMock", mock_session.rollback).assert_not_called()

    async def test_transaction_rollback_on_exception(
        self, transaction_manager: TransactionManager, mock_session: AsyncSession
    ) -> None:
        """Test transaction rollback on exception."""
        with pytest.raises(ValueError):
            async with transaction_manager:
                raise ValueError("Test exception")

        cast("AsyncMock", mock_session.rollback).assert_called_once()
        cast("AsyncMock", mock_session.commit).assert_not_called()

    async def test_transaction_nested(self, mock_session: AsyncSession) -> None:
        """Test nested transaction behavior."""
        outer_manager = TransactionManager(mock_session)
        inner_manager = TransactionManager(mock_session)

        async with outer_manager, inner_manager:
            pass

        # Both should commit (or use savepoints in real implementation)
        assert cast("AsyncMock", mock_session.commit).call_count == 2

    async def test_transaction_explicit_rollback(
        self, transaction_manager: TransactionManager, mock_session: AsyncSession
    ) -> None:
        """Test explicit rollback."""
        async with transaction_manager:
            await transaction_manager.rollback()

        cast("AsyncMock", mock_session.rollback).assert_called_once()
        # Should NOT commit after explicit rollback
        cast("AsyncMock", mock_session.commit).assert_not_called()


@pytest.mark.asyncio
class TestSessionDependencies:
    """Test session dependency injection functions."""

    @pytest_asyncio.fixture
    async def mock_database_manager(self) -> AsyncGenerator[DatabaseManager, None]:
        """Create a mock database manager."""
        manager = Mock(spec=DatabaseManager)
        mock_engine = Mock(spec=AsyncEngine)
        manager.get_engine = AsyncMock(return_value=mock_engine)
        yield manager

    async def test_get_db_dependency(
        self, mock_database_manager: DatabaseManager
    ) -> None:
        """Test the get_db dependency function."""
        with (
            patch(
                "pattern_stack.atoms.data.session.get_session_manager"
            ) as mock_get_manager,
            patch("os.getenv") as mock_getenv,
        ):
            mock_getenv.return_value = "postgresql://test:test@localhost/test"
            mock_session_manager = Mock()
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager.get_session.return_value.__aenter__ = AsyncMock(
                return_value=mock_session
            )
            mock_session_manager.get_session.return_value.__aexit__ = AsyncMock()
            mock_get_manager.return_value = mock_session_manager

            async for session in get_db():
                assert session == mock_session
                break

    async def test_get_db_dependency_missing_url(self) -> None:
        """Test the get_db dependency function with missing DATABASE_URL."""
        with patch("os.getenv") as mock_getenv:
            mock_getenv.return_value = None

            with pytest.raises(ValueError, match="No database URL provided"):
                async for _ in get_db():
                    break

    async def test_get_db_read_dependency(self) -> None:
        """Test the get_db_read dependency function."""
        with (
            patch.dict("os.environ", {"DATABASE_URL": "sqlite+aiosqlite:///:memory:"}),
            patch(
                "pattern_stack.atoms.data.session.get_session_manager"
            ) as mock_get_manager,
        ):
            mock_session_manager = Mock()
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager.get_session.return_value.__aenter__ = AsyncMock(
                return_value=mock_session
            )
            mock_session_manager.get_session.return_value.__aexit__ = AsyncMock()
            mock_get_manager.return_value = mock_session_manager

            async for session in get_db_read():
                assert session == mock_session
                break

    async def test_get_db_write_dependency(self) -> None:
        """Test the get_db_write dependency function."""
        with (
            patch.dict("os.environ", {"DATABASE_URL": "sqlite+aiosqlite:///:memory:"}),
            patch(
                "pattern_stack.atoms.data.session.get_session_manager"
            ) as mock_get_manager,
        ):
            mock_session_manager = Mock()
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_manager.get_session.return_value.__aenter__ = AsyncMock(
                return_value=mock_session
            )
            mock_session_manager.get_session.return_value.__aexit__ = AsyncMock()
            mock_get_manager.return_value = mock_session_manager

            async for session in get_db_write():
                assert session == mock_session
                break

    async def test_session_dependency_decorator(self) -> None:
        """Test the session_dependency decorator."""

        @session_dependency
        async def test_function(db: AsyncSession) -> str:
            return "success"

        # Create a proper async generator mock
        mock_session = AsyncMock(spec=AsyncSession)

        async def async_generator() -> AsyncGenerator[AsyncSession, None]:
            yield mock_session

        with patch(
            "pattern_stack.atoms.data.session.get_db", return_value=async_generator()
        ):
            # The decorator should work with dependency injection
            # Call without passing db - let the decorator inject it
            result = await test_function()
            assert result == "success"


class TestSessionIntegration:
    """Test session integration with real database operations."""

    async def test_session_crud_operations(self, db: AsyncSession) -> None:
        """Test CRUD operations through session."""

        class TestModel(Base):
            __tablename__ = "test_session_crud"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        # Create
        instance = TestModel(name="test")
        db.add(instance)
        await db.commit()

        assert instance.id is not None

        # Read
        result = await db.execute(select(TestModel).where(TestModel.id == instance.id))
        found = result.scalar_one()
        assert found.name == "test"

        # Update
        found.name = "updated"
        await db.commit()

        result = await db.execute(select(TestModel).where(TestModel.id == instance.id))
        updated = result.scalar_one()
        assert updated.name == "updated"

        # Delete
        await db.delete(updated)
        await db.commit()

        result = await db.execute(select(TestModel).where(TestModel.id == instance.id))
        assert result.scalar_one_or_none() is None

    async def test_session_transaction_rollback(self, db: AsyncSession) -> None:
        """Test transaction rollback behavior."""

        class TestModel(Base):
            __tablename__ = "test_session_rollback"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        # Create instance and commit
        instance = TestModel(name="original")
        db.add(instance)
        await db.commit()

        # Begin transaction and modify
        instance.name = "modified"

        # Rollback without commit
        await db.rollback()

        # Refresh from database
        await db.refresh(instance)
        assert instance.name == "original"

    async def test_session_concurrent_access(self, database_url: str) -> None:
        """Test concurrent session access."""
        # Skip this test for SQLite as it doesn't support proper connection pooling
        if "sqlite" in database_url:
            pytest.skip("SQLite doesn't support connection pooling")

        class TestModel(Base):
            __tablename__ = "test_concurrent"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        config = DatabaseConfig(pool_size=5, max_overflow=10)
        manager = DatabaseManager(database_url, config)

        try:
            # Create multiple sessions concurrently
            # Ensure table exists before concurrent operations
            engine = await manager.get_engine()
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            async def create_record(session_id: int) -> None:
                session_manager = AsyncSessionManager(
                    await manager.get_engine(),
                    SessionConfig(),
                )

                async with session_manager.get_session() as session:
                    instance = TestModel(name=f"record_{session_id}")
                    session.add(instance)
                    await session.commit()

            # Run concurrent operations
            await asyncio.gather(*[create_record(i) for i in range(10)])

            # Verify all records were created
            session_manager = AsyncSessionManager(
                await manager.get_engine(),
                SessionConfig(),
            )

            async with session_manager.get_session() as session:
                result = await session.execute(select(TestModel))
                records = result.scalars().all()
                assert len(records) == 10

        finally:
            await manager.close()


class TestSessionPerformance:
    """Test session performance characteristics."""

    @pytest.mark.benchmark(group="session_operations")
    async def test_session_creation_performance(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Benchmark session creation and basic operations."""

        async def session_operations() -> None:
            config = DatabaseConfig(pool_size=2, max_overflow=0)
            manager = DatabaseManager(database_url, config)

            try:
                engine = await manager.get_engine()
                session_manager = AsyncSessionManager(engine, SessionConfig())

                async with session_manager.get_session() as session:
                    # Perform a simple query
                    await session.execute(select(1))

            finally:
                await manager.close()

        await benchmark(session_operations)

    @pytest.mark.asyncio
    @pytest.mark.benchmark(group="session_creation")
    async def test_session_lifecycle_performance(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Benchmark complete session lifecycle including database operations."""
        from pattern_stack.atoms.data.database import Base

        config = DatabaseConfig(pool_size=5, max_overflow=10)
        db_manager = DatabaseManager(database_url, config)

        try:
            engine = await db_manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())

            # Ensure table exists
            async with (
                session_manager.get_session() as session,
                session.bind.begin() as conn,
            ):
                await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

            async def session_operations() -> int:
                async with session_manager.get_session() as session:
                    # Simple query to test session overhead
                    result = await session.execute(select(1))
                    return result.scalar() or 0

            result = await benchmark(session_operations)
            assert result == 1

        finally:
            await db_manager.close()

    @pytest.mark.asyncio
    @pytest.mark.benchmark(group="memory_usage")
    async def test_session_memory_cleanup(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Test that sessions properly clean up memory."""
        config = DatabaseConfig(pool_size=5, max_overflow=10)
        db_manager = DatabaseManager(database_url, config)

        try:
            engine = await db_manager.get_engine()

            async def session_cleanup_test() -> int:
                session_count = 0

                # Create and dispose many sessions
                for _ in range(100):
                    session_manager = AsyncSessionManager(engine, SessionConfig())
                    async with session_manager.get_session() as session:
                        await session.execute(select(1))
                        session_count += 1

                return session_count

            result = await benchmark(session_cleanup_test)
            assert result == 100

        finally:
            await db_manager.close()

    async def test_session_pool_exhaustion_handling(self, database_url: str) -> None:
        """Test behavior when connection pool is exhausted."""

        # Skip this test for SQLite as it doesn't support proper connection pooling
        if "sqlite" in database_url:
            pytest.skip("SQLite doesn't support connection pooling")

        # Create a small pool to test exhaustion
        config = DatabaseConfig(pool_size=1, max_overflow=0, pool_timeout=1)
        manager = DatabaseManager(database_url, config)
        sessions = []  # Initialize before try block

        try:
            engine = await manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())

            # Hold one session and ensure it has a connection
            session1 = session_manager.get_session()
            sess1 = await session1.__aenter__()
            sessions.append(sess1)
            # Force connection acquisition
            await sess1.execute(text("SELECT 1"))

            # Try to get another session - should timeout
            # SQLAlchemy raises sqlalchemy.exc.TimeoutError when pool is exhausted
            from sqlalchemy.exc import TimeoutError as SQLAlchemyTimeoutError

            with pytest.raises(SQLAlchemyTimeoutError):
                # The timeout happens when we actually try to acquire a connection
                async with session_manager.get_session() as session2:
                    # Force connection acquisition by executing a query
                    await session2.execute(text("SELECT 1"))
                    sessions.append(session2)

        finally:
            # Clean up sessions
            for session in sessions:
                with contextlib.suppress(Exception):
                    await session.close()
            await manager.close()


def test_get_session_manager_integration() -> None:
    """Test get_session_manager function integration."""
    url = "postgresql+asyncpg://user:pass@localhost/test"

    with patch(
        "pattern_stack.atoms.data.session.get_database_manager"
    ) as mock_get_db_manager:
        mock_db_manager = Mock()
        mock_engine = AsyncMock()
        mock_sync_engine = Mock()
        mock_db_manager.get_engine = AsyncMock(return_value=mock_engine)
        mock_db_manager.get_sync_engine = Mock(return_value=mock_sync_engine)
        mock_get_db_manager.return_value = mock_db_manager

        session_manager = get_session_manager(url)

        assert session_manager is not None
        assert isinstance(session_manager, AsyncSessionManager)
        mock_get_db_manager.assert_called_once_with(url, None)
        mock_db_manager.get_sync_engine.assert_called_once()
