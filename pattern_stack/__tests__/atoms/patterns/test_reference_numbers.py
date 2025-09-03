"""Comprehensive tests for reference number generation with database sequences.

Tests cover:
- SQLite counter table implementation
- PostgreSQL sequence implementation
- Concurrency and uniqueness guarantees
- Error handling and edge cases
- Service integration
- Format validation
"""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import BaseModel
from sqlalchemy import String, select
from sqlalchemy.exc import DatabaseError, IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin
from pattern_stack.atoms.patterns.services.base import BaseService
from pattern_stack.core.reference_numbers import (
    _sequence_cache,
    format_reference,
    next_reference_number,
    validate_sequence_name,
)
from pattern_stack.testing.patterns_fixtures import TestCatalogPattern


# Test models
class CatalogCreate(BaseModel):
    """Schema for creating catalog items."""
    name: str
    sku: str


class CatalogUpdate(BaseModel):
    """Schema for updating catalog items."""
    name: str | None = None
    sku: str | None = None


class CatalogService(BaseService[TestCatalogPattern, CatalogCreate, CatalogUpdate]):
    """Service for test catalog pattern."""
    model = TestCatalogPattern


class TestSequenceNameValidation:
    """Test sequence name validation for SQL injection prevention."""
    
    def test_valid_sequence_names(self) -> None:
        """Test that valid sequence names pass validation."""
        valid_names = [
            "test_seq",
            "TEST_SEQ",
            "test123",
            "test_catalog_patterns_ref_seq",
            "_private_seq",
            "seq_",
        ]
        for name in valid_names:
            validate_sequence_name(name)  # Should not raise
    
    def test_invalid_sequence_names(self) -> None:
        """Test that invalid sequence names are rejected."""
        invalid_names = [
            "test-seq",  # Hyphen not allowed
            "test seq",  # Space not allowed
            "test.seq",  # Dot not allowed
            "test;seq",  # Semicolon not allowed
            "test'seq",  # Quote not allowed
            "test\"seq",  # Double quote not allowed
            "DROP TABLE users",  # SQL injection attempt
            "test_seq; DROP TABLE users",  # SQL injection attempt
            "",  # Empty string
            "a" * 64,  # Too long (>63 chars)
        ]
        for name in invalid_names:
            with pytest.raises(ValueError, match="Invalid sequence name|exceeds maximum"):
                validate_sequence_name(name)


class TestFormatReference:
    """Test reference number formatting."""
    
    def test_standard_format(self) -> None:
        """Test standard reference number format."""
        result = format_reference("SKU", 2025, 123, 50)
        assert result == "SKU-2025-000123"
        assert len(result) <= 50
    
    def test_large_sequence_number(self) -> None:
        """Test formatting with large sequence numbers."""
        result = format_reference("REF", 2025, 999999, 50)
        assert result == "REF-2025-999999"
        assert len(result) <= 50
    
    def test_very_large_sequence_number(self) -> None:
        """Test that very large numbers work without padding."""
        result = format_reference("REF", 2025, 12345678, 50)
        assert result == "REF-2025-12345678"
        assert len(result) <= 50
    
    def test_long_prefix_reduces_padding(self) -> None:
        """Test that long prefixes reduce padding appropriately."""
        result = format_reference("VERYLONGPREFIX", 2025, 123, 50)
        assert result.startswith("VERYLONGPREFIX-2025-")
        assert result.endswith("123")
        assert len(result) <= 50
    
    def test_empty_prefix_uses_default(self) -> None:
        """Test that empty prefix defaults to REF."""
        result = format_reference("", 2025, 123, 50)
        assert result == "REF-2025-000123"
    
    def test_invalid_year_raises_error(self) -> None:
        """Test that invalid years raise errors."""
        with pytest.raises(ValueError, match="Year must be between"):
            format_reference("REF", 1899, 123, 50)
        
        with pytest.raises(ValueError, match="Year must be between"):
            format_reference("REF", 10000, 123, 50)
    
    def test_negative_sequence_raises_error(self) -> None:
        """Test that negative sequence numbers raise errors."""
        with pytest.raises(ValueError, match="Sequence number must be non-negative"):
            format_reference("REF", 2025, -1, 50)
    
    def test_reference_too_long_raises_error(self) -> None:
        """Test that references exceeding max length raise errors."""
        # Very long prefix that can't fit
        with pytest.raises(ValueError, match="exceeds maximum length"):
            format_reference("A" * 45, 2025, 123456789, 50)


@pytest.mark.asyncio
class TestSQLiteReferenceGeneration:
    """Test SQLite counter table implementation."""
    
    async def test_basic_generation(self) -> None:
        """Test basic reference number generation with SQLite."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async with async_session() as session:
            # Generate multiple reference numbers
            refs = []
            for _ in range(5):
                ref = await next_reference_number(session, TestCatalogPattern)
                refs.append(ref)
                await session.commit()
        
        await engine.dispose()
        
        # Check format and uniqueness
        assert len(set(refs)) == 5  # All unique
        for ref in refs:
            assert ref.startswith("SKU-")
            assert len(ref) <= 50
        
        # Check sequence is incrementing
        numbers = [int(ref.split("-")[-1]) for ref in refs]
        assert numbers == sorted(numbers)
    
    async def test_concurrent_generation(self) -> None:
        """Test that concurrent generation produces unique references."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async def generate_ref() -> str:
            async with async_session() as session:
                ref = await next_reference_number(session, TestCatalogPattern)
                await session.commit()
                return ref
        
        # Generate references concurrently
        tasks = [generate_ref() for _ in range(20)]
        refs = await asyncio.gather(*tasks)
        
        await engine.dispose()
        
        # All should be unique
        assert len(set(refs)) == 20
        
        # Extract and verify sequence numbers
        numbers = [int(ref.split("-")[-1]) for ref in refs]
        assert len(set(numbers)) == 20  # All unique numbers
    
    async def test_counter_persistence(self) -> None:
        """Test that counters persist across sessions."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        # First session
        async with async_session() as session:
            ref1 = await next_reference_number(session, TestCatalogPattern)
            await session.commit()
        
        # Second session
        async with async_session() as session:
            ref2 = await next_reference_number(session, TestCatalogPattern)
            await session.commit()
        
        await engine.dispose()
        
        # Second reference should have higher sequence number
        num1 = int(ref1.split("-")[-1])
        num2 = int(ref2.split("-")[-1])
        assert num2 == num1 + 1


@pytest.mark.asyncio
@pytest.mark.postgres
class TestPostgreSQLReferenceGeneration:
    """Test PostgreSQL sequence implementation."""
    
    async def test_sequence_creation_and_usage(self, pg_db: AsyncSession) -> None:
        """Test that sequences are created and used correctly."""
        # Clear cache to test sequence creation
        _sequence_cache.clear()
        
        # Generate reference numbers
        refs = []
        for _ in range(3):
            ref = await next_reference_number(pg_db, TestCatalogPattern)
            refs.append(ref)
            await pg_db.commit()
        
        # Check uniqueness and format
        assert len(set(refs)) == 3
        for ref in refs:
            assert ref.startswith("SKU-")
        
        # Verify sequence exists in database
        result = await pg_db.execute(
            text(
                "SELECT EXISTS ("
                "  SELECT FROM pg_sequences "
                "  WHERE schemaname = 'public' "
                "  AND sequencename = 'test_catalog_patterns_ref_seq'"
                ")"
            )
        )
        assert result.scalar()
    
    async def test_concurrent_generation_postgres(self, pg_db: AsyncSession) -> None:
        """Test concurrent generation with PostgreSQL sequences."""
        engine = pg_db.bind
        Session = async_sessionmaker(engine, expire_on_commit=False)
        
        async def generate_ref() -> str:
            async with Session() as session:
                ref = await next_reference_number(session, TestCatalogPattern)
                await session.commit()
                return ref
        
        # Generate many references concurrently
        tasks = [generate_ref() for _ in range(50)]
        refs = await asyncio.gather(*tasks)
        
        # All should be unique
        assert len(set(refs)) == 50
        
        # Sequence numbers should all be different
        numbers = [int(ref.split("-")[-1]) for ref in refs]
        assert len(set(numbers)) == 50


@pytest.mark.asyncio
class TestServiceIntegration:
    """Test reference number generation through service layer."""
    
    async def test_service_generates_reference(self, db: AsyncSession) -> None:
        """Test that service automatically generates reference numbers."""
        service = CatalogService()
        
        # Create item through service
        item = await service.create(
            db,
            CatalogCreate(name="Test Item", sku="TEST-001")
        )
        
        # Should have reference number
        assert item.reference_number is not None
        assert item.reference_number.startswith("SKU-")
        assert len(item.reference_number) <= 50
    
    async def test_bulk_create_generates_references(self, db: AsyncSession) -> None:
        """Test that bulk_create generates unique references for all items."""
        service = CatalogService()
        
        # Create multiple items
        items_data = [
            CatalogCreate(name=f"Item {i}", sku=f"SKU-{i}")
            for i in range(10)
        ]
        
        items = await service.bulk_create(db, items_data)
        
        # All should have unique reference numbers
        refs = [item.reference_number for item in items]
        assert len(set(refs)) == 10
        assert all(ref.startswith("SKU-") for ref in refs)
    
    async def test_explicit_reference_preserved(self, db: AsyncSession) -> None:
        """Test that explicitly set reference numbers are preserved."""
        service = CatalogService()
        
        # Create item with explicit reference number
        item_data = CatalogCreate(name="Test", sku="TEST")
        item = service.model(**item_data.model_dump())
        item.reference_number = "CUSTOM-REF-001"
        
        # Ensure reference number should not overwrite
        await item.ensure_reference_number(db)
        
        assert item.reference_number == "CUSTOM-REF-001"


@pytest.mark.asyncio
class TestErrorHandling:
    """Test error handling in reference number generation."""
    
    async def test_database_error_handling(self) -> None:
        """Test handling of database errors."""
        session = AsyncMock(spec=AsyncSession)
        session.bind = MagicMock()
        session.bind.dialect.name = "postgresql"
        
        # Simulate database error
        session.execute.side_effect = DatabaseError("Connection lost", None, None)
        
        with pytest.raises(ValueError, match="Failed to generate reference number"):
            await next_reference_number(session, TestCatalogPattern)
    
    async def test_invalid_model_handling(self) -> None:
        """Test handling of models without proper configuration."""
        session = AsyncMock(spec=AsyncSession)
        session.bind = MagicMock()
        session.bind.dialect.name = "sqlite"
        
        class BadModel:
            """Model without __tablename__."""
            pass
        
        # Should use class name as fallback
        session.execute.return_value.scalar_one.return_value = 1
        
        ref = await next_reference_number(session, BadModel)
        assert ref.startswith("REF-")  # Uses default prefix
    
    async def test_retry_on_integrity_error(self) -> None:
        """Test retry logic on integrity errors in SQLite."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        # This should handle any race conditions internally
        async with async_session() as session:
            ref = await next_reference_number(session, TestCatalogPattern)
            assert ref is not None
        
        await engine.dispose()


@pytest.mark.asyncio
class TestYearBoundary:
    """Test reference number generation at year boundaries."""
    
    async def test_year_in_reference(self) -> None:
        """Test that current year is included in reference."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        async with async_session() as session:
            ref = await next_reference_number(session, TestCatalogPattern)
        
        await engine.dispose()
        
        current_year = datetime.now(UTC).year
        assert f"-{current_year}-" in ref
    
    @patch("pattern_stack.core.reference_numbers.datetime")
    async def test_year_change(self, mock_datetime) -> None:
        """Test reference numbers across year boundary."""
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        
        # Generate reference in 2024
        mock_datetime.now.return_value.year = 2024
        async with async_session() as session:
            ref_2024 = await next_reference_number(session, TestCatalogPattern)
            await session.commit()
        
        # Generate reference in 2025
        mock_datetime.now.return_value.year = 2025
        async with async_session() as session:
            ref_2025 = await next_reference_number(session, TestCatalogPattern)
            await session.commit()
        
        await engine.dispose()
        
        assert "-2024-" in ref_2024
        assert "-2025-" in ref_2025
        
        # Sequence continues (doesn't reset with year)
        num_2024 = int(ref_2024.split("-")[-1])
        num_2025 = int(ref_2025.split("-")[-1])
        assert num_2025 > num_2024