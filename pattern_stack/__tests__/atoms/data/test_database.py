"""Tests for database engine and connection management."""

import asyncio
import os
from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import Mock, patch

import pytest
import pytest_asyncio
from sqlalchemy import Integer, String
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import (
    Base,
    DatabaseConfig,
    DatabaseEngine,
    DatabaseManager,
    ReadReplicaManager,
    _db_engine,
    create_async_engine_with_config,
    create_sync_engine_with_config,
    get_database_manager,
)


class TestDatabaseConfig:
    """Test database configuration class."""

    def test_default_config(self) -> None:
        """Test default configuration values."""
        config = DatabaseConfig()

        assert config.pool_size == 10
        assert config.max_overflow == 20
        assert config.pool_timeout == 30
        assert config.pool_recycle == 3600
        assert config.echo is False
        assert config.echo_pool is False

    def test_config_from_env(self) -> None:
        """Test configuration from environment variables."""
        with patch.dict(
            os.environ,
            {
                "DB_POOL_SIZE": "15",
                "DB_MAX_OVERFLOW": "25",
                "DB_POOL_TIMEOUT": "45",
                "DB_POOL_RECYCLE": "7200",
                "DB_ECHO": "true",
                "DB_ECHO_POOL": "true",
            },
        ):
            config = DatabaseConfig.from_env()

            assert config.pool_size == 15
            assert config.max_overflow == 25
            assert config.pool_timeout == 45
            assert config.pool_recycle == 7200
            assert config.echo is True
            assert config.echo_pool is True

    def test_config_validation(self) -> None:
        """Test configuration validation."""
        # Valid config should not raise
        DatabaseConfig(pool_size=5, max_overflow=10)

        # Invalid pool_size should raise
        with pytest.raises(ValueError, match="pool_size must be positive"):
            DatabaseConfig(pool_size=0)

        # Invalid max_overflow should raise
        with pytest.raises(ValueError, match="max_overflow must be non-negative"):
            DatabaseConfig(max_overflow=-1)

        # Invalid pool_timeout should raise
        with pytest.raises(ValueError, match="pool_timeout must be positive"):
            DatabaseConfig(pool_timeout=0)

    def test_to_engine_kwargs(self) -> None:
        """Test conversion to engine kwargs."""
        config = DatabaseConfig(
            pool_size=15,
            max_overflow=25,
            pool_timeout=45,
            pool_recycle=7200,
            echo=True,
            echo_pool=True,
        )

        kwargs = config.to_engine_kwargs()

        assert kwargs["pool_size"] == 15
        assert kwargs["max_overflow"] == 25
        assert kwargs["pool_timeout"] == 45
        assert kwargs["pool_recycle"] == 7200
        assert kwargs["echo"] is True
        assert kwargs["echo_pool"] is True


class TestDatabaseEngine:
    """Test DatabaseEngine singleton."""

    def test_singleton_behavior(self) -> None:
        """Test that DatabaseEngine is a singleton."""
        engine1 = DatabaseEngine()
        engine2 = DatabaseEngine()

        assert engine1 is engine2

    def test_reset_clears_engine(self) -> None:
        """Test that reset clears the engine instance."""
        engine = DatabaseEngine()
        engine._engine = Mock()  # type: ignore[assignment]

        engine.reset()
        assert engine._engine is None

    def test_global_instance(self) -> None:
        """Test that _db_engine is the same instance."""
        assert isinstance(_db_engine, DatabaseEngine)
        assert _db_engine is DatabaseEngine()


class TestDatabaseManager:
    """Test database manager functionality."""

    def test_database_manager_creation(self) -> None:
        """Test creating a database manager."""
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=5)

        manager = DatabaseManager(url, config)

        assert manager.url == url
        assert manager.config == config

    @pytest_asyncio.fixture
    async def mock_database_manager(self) -> AsyncGenerator[DatabaseManager, None]:
        """Create a mock database manager for testing."""
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=2, max_overflow=0)

        manager = DatabaseManager(url, config)
        yield manager

        if manager._engine:
            await manager.close()

    async def test_get_engine_creates_engine(
        self, mock_database_manager: DatabaseManager
    ) -> None:
        """Test that get_engine creates an engine."""
        engine = await mock_database_manager.get_engine()

        assert engine is not None
        assert isinstance(engine, AsyncEngine)

    async def test_get_engine_reuses_engine(
        self, mock_database_manager: DatabaseManager
    ) -> None:
        """Test that get_engine reuses the same engine."""
        engine1 = await mock_database_manager.get_engine()
        engine2 = await mock_database_manager.get_engine()

        assert engine1 is engine2

    async def test_close_disposes_engine(
        self, mock_database_manager: DatabaseManager
    ) -> None:
        """Test that close disposes the engine."""
        _ = await mock_database_manager.get_engine()  # Ensure engine is created

        await mock_database_manager.close()

        # Engine should be disposed
        assert mock_database_manager._engine is None

    async def test_context_manager(self) -> None:
        """Test using DatabaseManager as a context manager."""
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=2)

        async with DatabaseManager(url, config) as manager:
            engine = await manager.get_engine()
            assert engine is not None

    def test_sync_engine_creation(self) -> None:
        """Test creating a sync engine."""
        url = "postgresql://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=5)

        manager = DatabaseManager(url, config)
        sync_engine = manager.get_sync_engine()

        assert sync_engine is not None
        assert isinstance(sync_engine, Engine)


class TestReadReplicaManager:
    """Test read replica management."""

    def test_read_replica_manager_creation(self) -> None:
        """Test creating a read replica manager."""
        primary_url = "postgresql+asyncpg://user:pass@primary/test"
        replica_urls = [
            "postgresql+asyncpg://user:pass@replica1/test",
            "postgresql+asyncpg://user:pass@replica2/test",
        ]
        config = DatabaseConfig(pool_size=5)

        manager = ReadReplicaManager(primary_url, replica_urls, config)

        assert manager.primary_url == primary_url
        assert manager.replica_urls == replica_urls
        assert manager.config == config

    def test_replica_selection_round_robin(self) -> None:
        """Test that replica selection uses round-robin."""
        primary_url = "postgresql+asyncpg://user:pass@primary/test"
        replica_urls = [
            "postgresql+asyncpg://user:pass@replica1/test",
            "postgresql+asyncpg://user:pass@replica2/test",
        ]
        config = DatabaseConfig(pool_size=2)

        manager = ReadReplicaManager(primary_url, replica_urls, config)

        # Should cycle through replicas
        assert manager._select_replica_url() == replica_urls[0]
        assert manager._select_replica_url() == replica_urls[1]
        assert manager._select_replica_url() == replica_urls[0]  # Back to first

    def test_no_replicas_uses_primary(self) -> None:
        """Test that no replicas falls back to primary."""
        primary_url = "postgresql+asyncpg://user:pass@primary/test"
        replica_urls: list[str] = []
        config = DatabaseConfig(pool_size=2)

        manager = ReadReplicaManager(primary_url, replica_urls, config)

        assert manager._select_replica_url() == primary_url

    @pytest_asyncio.fixture
    async def mock_replica_manager(self) -> AsyncGenerator[ReadReplicaManager, None]:
        """Create a mock replica manager for testing."""
        primary_url = "postgresql+asyncpg://user:pass@primary/test"
        replica_urls = [
            "postgresql+asyncpg://user:pass@replica1/test",
        ]
        config = DatabaseConfig(pool_size=2, max_overflow=0)

        manager = ReadReplicaManager(primary_url, replica_urls, config)
        yield manager

        await manager.close()

    async def test_get_read_engine(
        self, mock_replica_manager: ReadReplicaManager
    ) -> None:
        """Test getting a read engine."""
        engine = await mock_replica_manager.get_read_engine()

        assert engine is not None
        assert isinstance(engine, AsyncEngine)

    async def test_get_write_engine(
        self, mock_replica_manager: ReadReplicaManager
    ) -> None:
        """Test getting a write engine (primary)."""
        engine = await mock_replica_manager.get_write_engine()

        assert engine is not None
        assert isinstance(engine, AsyncEngine)


class TestEngineCreation:
    """Test engine creation functions."""

    def test_create_async_engine_with_config(self) -> None:
        """Test creating async engine with config."""
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=5, echo=True)

        with patch(
            "pattern_stack.atoms.data.database.create_async_engine"
        ) as mock_create:
            mock_engine = Mock()
            mock_create.return_value = mock_engine

            engine = create_async_engine_with_config(url, config)

            assert engine == mock_engine
            mock_create.assert_called_once()
            args, kwargs = mock_create.call_args
            assert args[0] == url
            assert kwargs["pool_size"] == 5
            assert kwargs["echo"] is True

    def test_create_sync_engine_with_config(self) -> None:
        """Test creating sync engine with config."""
        url = "postgresql://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=5, echo=True)

        with patch("pattern_stack.atoms.data.database.create_engine") as mock_create:
            mock_engine = Mock()
            mock_create.return_value = mock_engine

            engine = create_sync_engine_with_config(url, config)

            assert engine == mock_engine
            mock_create.assert_called_once()
            args, kwargs = mock_create.call_args
            assert args[0] == url
            assert kwargs["pool_size"] == 5
            assert kwargs["echo"] is True


class TestGlobalDatabaseManager:
    """Test global database manager functions."""

    def test_get_database_manager_creates_manager(self) -> None:
        """Test that get_database_manager creates a manager."""
        url = "postgresql+asyncpg://user:pass@localhost/test"

        with patch.object(_db_engine, "_manager", None):
            manager = get_database_manager(url)

            assert manager is not None
            assert isinstance(manager, DatabaseManager)
            assert manager.url == url

    def test_get_database_manager_reuses_manager(self) -> None:
        """Test that get_database_manager reuses existing manager."""
        url = "postgresql+asyncpg://user:pass@localhost/test"

        with patch.object(_db_engine, "_manager", None):
            manager1 = get_database_manager(url)
            manager2 = get_database_manager(url)  # Same URL

            assert manager1 is manager2

    def test_get_database_manager_different_url_creates_new(self) -> None:
        """Test that different URL creates new manager."""
        url1 = "postgresql+asyncpg://user:pass@localhost/test1"
        url2 = "postgresql+asyncpg://user:pass@localhost/test2"

        with patch.object(_db_engine, "_manager", None):
            manager1 = get_database_manager(url1)
            manager2 = get_database_manager(url2)

            assert manager1 is not manager2
            assert manager1.url == url1
            assert manager2.url == url2


@pytest.mark.asyncio
class TestBase:
    """Test Base model functionality."""

    async def test_base_model_table_creation(self, db: AsyncSession) -> None:
        """Test that Base models can create tables."""

        class TestModel(Base):
            __tablename__ = "test_base_model"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        # Should be able to create and query instances
        instance = TestModel(name="test")
        db.add(instance)
        await db.commit()

        assert instance.id is not None

    async def test_base_metadata_reset(self, db: AsyncSession) -> None:
        """Test that Base metadata can be reset."""

        class TestModel(Base):
            __tablename__ = "test_metadata_reset"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        # Drop tables
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)  # type: ignore[union-attr]

        # Should work without errors
        assert True


class TestPerformanceBenchmarks:
    """Test performance benchmarks for database operations."""

    @pytest.mark.benchmark(group="connection_pool")
    def test_connection_pool_initialization_performance(self, benchmark: Any) -> None:
        """Benchmark connection pool initialization time."""

        def create_manager() -> DatabaseManager:
            url = "postgresql+asyncpg://user:pass@localhost/test"
            config = DatabaseConfig(pool_size=10, max_overflow=20)
            return DatabaseManager(url, config)

        # Should initialize in under 100ms
        result = benchmark(create_manager)
        assert isinstance(result, DatabaseManager)

    @pytest.mark.asyncio
    @pytest.mark.benchmark(group="connection_pool")
    async def test_connection_pool_under_load(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Test connection pool performance under load."""
        from sqlalchemy import literal, select

        from pattern_stack.atoms.data.database import Base
        from pattern_stack.atoms.data.session import AsyncSessionManager, SessionConfig

        # Small pool to test contention
        config = DatabaseConfig(pool_size=2, max_overflow=5, pool_timeout=5)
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

            async def pool_stress_test() -> int:
                async def database_operation(operation_id: int) -> int:
                    async with session_manager.get_session() as session:
                        # Simulate some work
                        result = await session.execute(select(literal(operation_id)))
                        # Small delay to hold connection longer
                        await asyncio.sleep(0.001)
                        return result.scalar() or 0

                # Run more operations than pool size to test contention
                tasks = [database_operation(i) for i in range(20)]
                results = await asyncio.gather(*tasks)
                return len(results)

            result = await benchmark(pool_stress_test)
            assert result == 20

        finally:
            await db_manager.close()

    def test_engine_disposal_cleanup(self) -> None:
        """Test that engines are properly cleaned up."""
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=2)

        manager = DatabaseManager(url, config)

        # Verify cleanup doesn't raise errors
        import gc

        del manager
        gc.collect()

        assert True  # No exception means success
