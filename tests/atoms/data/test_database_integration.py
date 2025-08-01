"""Integration tests for database components using the test framework."""

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


@pytest.mark.unit  # Using SQLite in-memory, so these are fast unit tests
@pytest.mark.asyncio
class TestDatabaseIntegration:
    """Integration tests for database functionality."""

    async def test_engine_connection(self, async_engine: AsyncEngine):
        """Test that we can connect and execute queries."""
        async with async_engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

    async def test_database_lifecycle(self, async_engine: AsyncEngine):
        """Test database lifecycle with test fixtures."""
        # Using the test fixture ensures we use the in-memory SQLite database
        # instead of trying to connect to a real PostgreSQL instance

        # Verify we can use the engine from the fixture
        async with async_engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

        # The fixture handles cleanup automatically

    async def test_connection_pooling(self, async_engine: AsyncEngine):
        """Test that connection pooling works correctly."""
        # Open multiple connections
        connections = []
        for _ in range(3):
            conn = await async_engine.connect()
            connections.append(conn)

        # All should be able to execute
        for conn in connections:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1

        # Close all connections
        for conn in connections:
            await conn.close()

    async def test_database_tables_creation(self, async_engine: AsyncEngine):
        """Test that Base metadata creates tables correctly."""
        from pattern_stack.atoms.data.base import Base

        # Create all tables
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Verify metadata is set up correctly
        assert Base.metadata.naming_convention is not None
        assert "pk" in Base.metadata.naming_convention
        assert "fk" in Base.metadata.naming_convention
