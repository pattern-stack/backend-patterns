"""Tests for database session management."""

import asyncio
from typing import Any, AsyncGenerator
from unittest.mock import AsyncMock, Mock, patch

import pytest
import pytest_asyncio
from sqlalchemy import Column, Integer, String, select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from pattern_stack.atoms.data.database import Base, DatabaseConfig, DatabaseManager
from pattern_stack.atoms.data.session import (
    AsyncSessionManager,
    get_db,
    get_db_read,
    get_db_write,
    get_session_manager,
    session_dependency,
    SessionConfig,
    TransactionManager,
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
        with patch("pattern_stack.atoms.data.session.async_sessionmaker") as mock_sessionmaker:
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_class = Mock()
            mock_session_class.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_class.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_sessionmaker.return_value = mock_session_class
            
            async with session_manager.get_session() as session:
                assert session == mock_session

    async def test_session_context_manager(
        self, session_manager: AsyncSessionManager
    ) -> None:
        """Test session manager as context manager."""
        with patch("pattern_stack.atoms.data.session.async_sessionmaker") as mock_sessionmaker:
            mock_session = AsyncMock(spec=AsyncSession)
            mock_session_class = Mock()
            mock_session_class.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_session_class.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_sessionmaker.return_value = mock_session_class
            
            async with session_manager as manager:
                async with manager.get_session() as session:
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
        
        mock_session.commit.assert_called_once()
        mock_session.rollback.assert_not_called()

    async def test_transaction_rollback_on_exception(
        self, transaction_manager: TransactionManager, mock_session: AsyncSession
    ) -> None:
        """Test transaction rollback on exception."""
        with pytest.raises(ValueError):
            async with transaction_manager:
                raise ValueError("Test exception")
        
        mock_session.rollback.assert_called_once()
        mock_session.commit.assert_not_called()

    async def test_transaction_nested(
        self, mock_session: AsyncSession
    ) -> None:
        """Test nested transaction behavior."""
        outer_manager = TransactionManager(mock_session)
        inner_manager = TransactionManager(mock_session)
        
        async with outer_manager:
            async with inner_manager:
                pass
        
        # Both should commit (or use savepoints in real implementation)
        assert mock_session.commit.call_count == 2

    async def test_transaction_explicit_rollback(
        self, transaction_manager: TransactionManager, mock_session: AsyncSession
    ) -> None:
        """Test explicit rollback."""
        async with transaction_manager:
            await transaction_manager.rollback()
        
        mock_session.rollback.assert_called_once()
        # Should still commit at the end since rollback was explicit
        mock_session.commit.assert_called_once()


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

    async def test_get_db_dependency(self, mock_database_manager: DatabaseManager) -> None:
        """Test the get_db dependency function."""
        with patch("pattern_stack.atoms.data.session.get_session_manager") as mock_get_manager:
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

    async def test_get_db_read_dependency(self) -> None:
        """Test the get_db_read dependency function."""
        with patch("pattern_stack.atoms.data.session.get_session_manager") as mock_get_manager:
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
        with patch("pattern_stack.atoms.data.session.get_session_manager") as mock_get_manager:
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
        
        with patch("pattern_stack.atoms.data.session.get_db") as mock_get_db:
            mock_session = AsyncMock(spec=AsyncSession)
            mock_get_db.return_value.__aiter__ = AsyncMock(
                return_value=iter([mock_session])
            )
            
            # The decorator should work with dependency injection
            result = await test_function(mock_session)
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
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)

        # Create
        instance = TestModel(name="test")
        db.add(instance)
        await db.commit()
        
        assert instance.id is not None
        
        # Read
        result = await db.execute(
            select(TestModel).where(TestModel.id == instance.id)
        )
        found = result.scalar_one()
        assert found.name == "test"
        
        # Update
        found.name = "updated"
        await db.commit()
        
        result = await db.execute(
            select(TestModel).where(TestModel.id == instance.id)
        )
        updated = result.scalar_one()
        assert updated.name == "updated"
        
        # Delete
        await db.delete(updated)
        await db.commit()
        
        result = await db.execute(
            select(TestModel).where(TestModel.id == instance.id)
        )
        assert result.scalar_one_or_none() is None

    async def test_session_transaction_rollback(self, db: AsyncSession) -> None:
        """Test transaction rollback behavior."""
        
        class TestModel(Base):
            __tablename__ = "test_session_rollback"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)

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
        
        class TestModel(Base):
            __tablename__ = "test_concurrent"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        config = DatabaseConfig(pool_size=5, max_overflow=10)
        manager = DatabaseManager(database_url, config)
        
        try:
            # Create multiple sessions concurrently
            async def create_record(session_id: int) -> None:
                session_manager = AsyncSessionManager(
                    await manager.get_engine(),
                    SessionConfig(),
                )
                
                async with session_manager.get_session() as session:
                    # Ensure table exists
                    async with session.bind.begin() as conn:  # type: ignore[attr-defined]
                        await conn.run_sync(Base.metadata.create_all)
                    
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

    async def test_session_pool_exhaustion_handling(self, database_url: str) -> None:
        """Test behavior when connection pool is exhausted."""
        
        # Create a small pool to test exhaustion
        config = DatabaseConfig(pool_size=1, max_overflow=0, pool_timeout=1)
        manager = DatabaseManager(database_url, config)
        
        try:
            engine = await manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())
            
            sessions = []
            
            # Hold one session
            session1 = session_manager.get_session()
            sessions.append(await session1.__aenter__())
            
            # Try to get another session - should timeout
            with pytest.raises(Exception):  # Could be TimeoutError or similar
                session2 = session_manager.get_session()
                sessions.append(await session2.__aenter__())
                
        finally:
            # Clean up sessions
            for session in sessions:
                try:
                    await session.close()
                except Exception:
                    pass
            await manager.close()


def test_get_session_manager_integration() -> None:
    """Test get_session_manager function integration."""
    url = "postgresql+asyncpg://user:pass@localhost/test"
    
    with patch("pattern_stack.atoms.data.session.get_database_manager") as mock_get_db_manager:
        mock_db_manager = Mock()
        mock_get_db_manager.return_value = mock_db_manager
        
        session_manager = get_session_manager(url)
        
        assert session_manager is not None
        mock_get_db_manager.assert_called_once_with(url, None)