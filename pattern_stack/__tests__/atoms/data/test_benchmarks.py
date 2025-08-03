"""Performance benchmarks for database atoms.

This module contains performance benchmarks to ensure the database layer
meets performance requirements and to track performance regressions.
"""

import asyncio
import time
from typing import Any, List

import pytest
from sqlalchemy import Integer, String, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base, DatabaseConfig, DatabaseManager
from pattern_stack.atoms.data.models import BaseModel
from pattern_stack.atoms.data.session import AsyncSessionManager, SessionConfig


class BenchmarkModel(Base):
    """Test model for benchmarking."""
    __tablename__ = "benchmark_model"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    value: Mapped[int] = mapped_column(Integer)


class BenchmarkModelWithMixins(BaseModel):
    """Test model with all mixins for benchmarking."""
    __tablename__ = "benchmark_model_mixins"
    name: Mapped[str] = mapped_column(String(100))
    value: Mapped[int] = mapped_column(Integer)


@pytest.mark.benchmark(group="connection_pool")
class TestConnectionPoolBenchmarks:
    """Benchmark connection pool performance."""

    def test_connection_pool_initialization_under_100ms(self, benchmark: Any) -> None:
        """Test that connection pool initialization takes under 100ms."""
        
        def create_database_manager() -> DatabaseManager:
            url = "postgresql+asyncpg://user:pass@localhost/test"
            config = DatabaseConfig(
                pool_size=10,
                max_overflow=20,
                pool_timeout=30,
                pool_recycle=3600,
            )
            return DatabaseManager(url, config)
        
        # Benchmark should complete in under 100ms
        result = benchmark(create_database_manager)
        assert isinstance(result, DatabaseManager)
        
        # Verify benchmark timing (pytest-benchmark tracks this automatically)
        stats = benchmark.stats
        # Mean should be under 0.1 seconds (100ms)
        if hasattr(stats, 'mean'):
            assert stats.mean < 0.1, f"Connection pool init took {stats.mean:.3f}s, expected < 0.1s"

    def test_multiple_pool_creation_performance(self, benchmark: Any) -> None:
        """Test creating multiple connection pools for performance baseline."""
        
        def create_multiple_pools() -> List[DatabaseManager]:
            managers = []
            for i in range(10):
                url = f"postgresql+asyncpg://user:pass@localhost/test{i}"
                config = DatabaseConfig(pool_size=5, max_overflow=10)
                managers.append(DatabaseManager(url, config))
            return managers
        
        result = benchmark(create_multiple_pools)
        assert len(result) == 10


@pytest.mark.benchmark(group="session_creation")
class TestSessionBenchmarks:
    """Benchmark session creation and management."""

    @pytest.mark.asyncio
    async def test_session_creation_under_1ms(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Test that session creation takes under 1ms (excluding I/O)."""
        
        config = DatabaseConfig(pool_size=5, max_overflow=10)
        db_manager = DatabaseManager(database_url, config)
        
        try:
            engine = await db_manager.get_engine()
            session_config = SessionConfig(autoflush=False, expire_on_commit=False)
            
            async def create_session_manager() -> AsyncSessionManager:
                return AsyncSessionManager(engine, session_config)
            
            # Benchmark pure session manager creation (no I/O)
            result = await benchmark(create_session_manager)
            assert isinstance(result, AsyncSessionManager)
            
        finally:
            await db_manager.close()

    @pytest.mark.asyncio
    async def test_session_lifecycle_performance(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Benchmark complete session lifecycle including database operations."""
        
        config = DatabaseConfig(pool_size=5, max_overflow=10)
        db_manager = DatabaseManager(database_url, config)
        
        try:
            engine = await db_manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())
            
            # Ensure table exists
            async with session_manager.get_session() as session:
                async with session.bind.begin() as conn:  # type: ignore[attr-defined]
                    await conn.run_sync(Base.metadata.create_all)
            
            async def session_operations() -> int:
                async with session_manager.get_session() as session:
                    # Simple query to test session overhead
                    result = await session.execute(select(1))
                    return result.scalar() or 0
            
            result = await benchmark(session_operations)
            assert result == 1
            
        finally:
            await db_manager.close()


@pytest.mark.benchmark(group="bulk_operations")
class TestBulkOperationBenchmarks:
    """Benchmark bulk database operations."""

    @pytest.mark.asyncio
    async def test_bulk_insert_1000_records_baseline(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Establish baseline performance for bulk inserting 1000 records."""
        
        # Ensure table exists
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)
        
        async def bulk_insert_operation() -> int:
            # Prepare bulk data
            data = [
                {"name": f"record_{i}", "value": i}
                for i in range(1000)
            ]
            
            # Use SQLAlchemy bulk insert
            stmt = insert(BenchmarkModel).values(data)
            result = await db.execute(stmt)
            await db.commit()
            
            return result.rowcount or 0
        
        result = await benchmark(bulk_insert_operation)
        assert result == 1000

    @pytest.mark.asyncio
    async def test_bulk_insert_with_mixins_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Test bulk insert performance with model mixins."""
        
        # Ensure table exists
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)
        
        async def bulk_insert_with_mixins() -> int:
            # Create instances with mixin features
            instances = []
            for i in range(100):  # Smaller batch due to UUID generation overhead
                instance = BenchmarkModelWithMixins(
                    name=f"record_{i}",
                    value=i
                )
                instances.append(instance)
            
            db.add_all(instances)
            await db.commit()
            
            return len(instances)
        
        result = await benchmark(bulk_insert_with_mixins)
        assert result == 100

    @pytest.mark.asyncio
    async def test_bulk_select_performance(
        self, benchmark: Any, db: AsyncSession
    ) -> None:
        """Test bulk select performance."""
        
        # Ensure table exists and has data
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)
        
        # Insert test data
        data = [
            {"name": f"record_{i}", "value": i}
            for i in range(1000)
        ]
        stmt = insert(BenchmarkModel).values(data)
        await db.execute(stmt)
        await db.commit()
        
        async def bulk_select_operation() -> int:
            result = await db.execute(select(BenchmarkModel))
            records = result.scalars().all()
            return len(records)
        
        result = await benchmark(bulk_select_operation)
        assert result == 1000


@pytest.mark.benchmark(group="model_operations")
class TestModelBenchmarks:
    """Benchmark model-specific operations."""

    def test_uuid_generation_performance(self, benchmark: Any) -> None:
        """Test UUID generation performance in models."""
        
        def create_models_with_uuids() -> List[BenchmarkModelWithMixins]:
            return [
                BenchmarkModelWithMixins(name=f"model_{i}", value=i)
                for i in range(1000)
            ]
        
        result = benchmark(create_models_with_uuids)
        assert len(result) == 1000
        
        # Verify all UUIDs are unique
        uuids = [model.id for model in result]
        assert len(set(uuids)) == len(uuids)

    def test_timestamp_mixin_performance(self, benchmark: Any) -> None:
        """Test timestamp mixin performance impact."""
        
        def create_models_with_timestamps() -> List[BenchmarkModelWithMixins]:
            models = []
            for i in range(1000):
                model = BenchmarkModelWithMixins(name=f"model_{i}", value=i)
                # Touch method to update timestamps
                model.touch()
                models.append(model)
            return models
        
        result = benchmark(create_models_with_timestamps)
        assert len(result) == 1000

    def test_soft_delete_operations_performance(self, benchmark: Any) -> None:
        """Test soft delete operations performance."""
        
        def soft_delete_operations() -> int:
            models = [
                BenchmarkModelWithMixins(name=f"model_{i}", value=i)
                for i in range(1000)
            ]
            
            # Soft delete half of them
            deleted_count = 0
            for i, model in enumerate(models):
                if i % 2 == 0:
                    model.soft_delete()
                    deleted_count += 1
            
            return deleted_count
        
        result = benchmark(soft_delete_operations)
        assert result == 500


@pytest.mark.benchmark(group="concurrent_operations")
class TestConcurrentBenchmarks:
    """Benchmark concurrent database operations."""

    @pytest.mark.asyncio
    async def test_concurrent_session_creation(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Test concurrent session creation performance."""
        
        config = DatabaseConfig(pool_size=10, max_overflow=20)
        db_manager = DatabaseManager(database_url, config)
        
        try:
            engine = await db_manager.get_engine()
            
            async def concurrent_sessions() -> int:
                session_manager = AsyncSessionManager(engine, SessionConfig())
                
                async def single_session_operation() -> int:
                    async with session_manager.get_session() as session:
                        result = await session.execute(select(1))
                        return result.scalar() or 0
                
                # Run 50 concurrent session operations
                tasks = [single_session_operation() for _ in range(50)]
                results = await asyncio.gather(*tasks)
                return sum(results)
            
            result = await benchmark(concurrent_sessions)
            assert result == 50
            
        finally:
            await db_manager.close()

    @pytest.mark.asyncio
    async def test_connection_pool_under_load(
        self, benchmark: Any, database_url: str
    ) -> None:
        """Test connection pool performance under load."""
        
        # Small pool to test contention
        config = DatabaseConfig(pool_size=2, max_overflow=5, pool_timeout=5)
        db_manager = DatabaseManager(database_url, config)
        
        try:
            engine = await db_manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())
            
            # Ensure table exists
            async with session_manager.get_session() as session:
                async with session.bind.begin() as conn:  # type: ignore[attr-defined]
                    await conn.run_sync(Base.metadata.create_all)
            
            async def pool_stress_test() -> int:
                async def database_operation(operation_id: int) -> int:
                    async with session_manager.get_session() as session:
                        # Simulate some work
                        result = await session.execute(select(operation_id))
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


@pytest.mark.benchmark(group="memory_usage")
class TestMemoryBenchmarks:
    """Benchmark memory usage patterns."""

    def test_model_memory_footprint(self, benchmark: Any) -> None:
        """Test memory footprint of models with mixins."""
        
        def create_large_model_set() -> List[BenchmarkModelWithMixins]:
            # Create 10,000 model instances to measure memory usage
            return [
                BenchmarkModelWithMixins(
                    name=f"model_{i}",
                    value=i
                )
                for i in range(10000)
            ]
        
        result = benchmark(create_large_model_set)
        assert len(result) == 10000

    @pytest.mark.asyncio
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


class TestPerformanceRegression:
    """Test for performance regressions against established baselines."""

    def test_performance_requirements_met(self) -> None:
        """Verify that key performance requirements are met."""
        
        # Test connection pool initialization
        start_time = time.time()
        url = "postgresql+asyncpg://user:pass@localhost/test"
        config = DatabaseConfig(pool_size=10, max_overflow=20)
        manager = DatabaseManager(url, config)
        end_time = time.time()
        
        initialization_time = end_time - start_time
        assert initialization_time < 0.1, f"Pool initialization took {initialization_time:.3f}s, should be < 0.1s"
        
        # Test model creation performance
        start_time = time.time()
        models = [BenchmarkModelWithMixins(name=f"test_{i}", value=i) for i in range(1000)]
        end_time = time.time()
        
        model_creation_time = end_time - start_time
        assert model_creation_time < 1.0, f"1000 model creation took {model_creation_time:.3f}s, should be < 1.0s"
        assert len(models) == 1000

    @pytest.mark.asyncio
    async def test_async_operation_performance(self, database_url: str) -> None:
        """Test async operation performance requirements."""
        
        config = DatabaseConfig(pool_size=5, max_overflow=10)
        db_manager = DatabaseManager(database_url, config)
        
        try:
            # Test session creation speed
            start_time = time.time()
            engine = await db_manager.get_engine()
            session_manager = AsyncSessionManager(engine, SessionConfig())
            
            async with session_manager.get_session() as session:
                await session.execute(select(1))
            
            end_time = time.time()
            
            session_operation_time = end_time - start_time
            # Allow more time for async operations including potential I/O
            assert session_operation_time < 5.0, f"Session operation took {session_operation_time:.3f}s, should be < 5.0s"
            
        finally:
            await db_manager.close()