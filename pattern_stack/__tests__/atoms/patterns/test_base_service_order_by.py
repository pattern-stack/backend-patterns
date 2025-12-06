"""Tests for BaseService.list() order_by parameter."""

import pytest
from pydantic import BaseModel as PydanticModel
from sqlalchemy import Integer, String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.models import BaseModel as ORMBaseModel
from pattern_stack.atoms.patterns.services import BaseService
from pattern_stack.testing.base import BaseServiceTest


class SortableItem(ORMBaseModel):
    """Model with multiple sortable fields for order_by tests."""

    __tablename__ = "test_sortable_items"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class SortableItemCreate(PydanticModel):
    """Schema for creating a sortable item."""

    name: str
    sort_order: int = 0
    priority: int = 0


class SortableItemUpdate(PydanticModel):
    """Schema for updating a sortable item."""

    name: str | None = None
    sort_order: int | None = None
    priority: int | None = None


class SortableItemService(
    BaseService[SortableItem, SortableItemCreate, SortableItemUpdate]
):
    """Service for SortableItem model."""

    model = SortableItem


@pytest.mark.integration
class TestBaseServiceOrderBy(BaseServiceTest):
    """Test suite for BaseService.list() order_by functionality."""

    @pytest.fixture
    def service(self) -> SortableItemService:
        """Provide SortableItemService instance."""
        return SortableItemService()

    async def _create_test_items(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> list[SortableItem]:
        """Create test items with various sort_order and priority values."""
        items = [
            SortableItemCreate(name="charlie", sort_order=3, priority=1),
            SortableItemCreate(name="alice", sort_order=1, priority=3),
            SortableItemCreate(name="bob", sort_order=2, priority=2),
        ]
        return await service.bulk_create(db_session, items)

    async def test_order_by_single_asc_field(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering by a single field in ascending order."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=["name"])

        assert count == 3
        assert [r.name for r in results] == ["alice", "bob", "charlie"]

    async def test_order_by_single_desc_field(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering by a single field in descending order using - prefix."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=["-name"])

        assert count == 3
        assert [r.name for r in results] == ["charlie", "bob", "alice"]

    async def test_order_by_numeric_field_asc(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering by a numeric field in ascending order."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=["sort_order"])

        assert count == 3
        assert [r.name for r in results] == ["alice", "bob", "charlie"]

    async def test_order_by_numeric_field_desc(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering by a numeric field in descending order."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=["-sort_order"])

        assert count == 3
        assert [r.name for r in results] == ["charlie", "bob", "alice"]

    async def test_order_by_multiple_fields(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering by multiple fields."""
        # Create items with same sort_order to test secondary ordering
        items = [
            SortableItemCreate(name="charlie", sort_order=1, priority=1),
            SortableItemCreate(name="alice", sort_order=1, priority=3),
            SortableItemCreate(name="bob", sort_order=2, priority=2),
        ]
        await service.bulk_create(db_session, items)

        results, count = await service.list(db_session, order_by=["sort_order", "name"])

        assert count == 3
        # First by sort_order (alice and charlie have 1, bob has 2)
        # Then by name within same sort_order (alice before charlie)
        assert [r.name for r in results] == ["alice", "charlie", "bob"]

    async def test_order_by_mixed_asc_desc(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test ordering with mixed ascending and descending fields."""
        items = [
            SortableItemCreate(name="charlie", sort_order=1, priority=1),
            SortableItemCreate(name="alice", sort_order=1, priority=3),
            SortableItemCreate(name="bob", sort_order=2, priority=2),
        ]
        await service.bulk_create(db_session, items)

        results, count = await service.list(
            db_session, order_by=["sort_order", "-name"]
        )

        assert count == 3
        # First by sort_order ASC, then by name DESC within same sort_order
        assert [r.name for r in results] == ["charlie", "alice", "bob"]

    async def test_order_by_invalid_field_raises_error(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test that invalid field names raise ValueError."""
        await self._create_test_items(db_session, service)

        with pytest.raises(ValueError) as exc_info:
            await service.list(db_session, order_by=["nonexistent_field"])

        assert "SortableItem has no field 'nonexistent_field'" in str(exc_info.value)

    async def test_order_by_invalid_desc_field_raises_error(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test that invalid field names with - prefix raise ValueError."""
        await self._create_test_items(db_session, service)

        with pytest.raises(ValueError) as exc_info:
            await service.list(db_session, order_by=["-nonexistent_field"])

        assert "SortableItem has no field 'nonexistent_field'" in str(exc_info.value)

    async def test_order_by_none_uses_default(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test that order_by=None uses default created_at DESC ordering."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=None)

        assert count == 3
        assert len(results) == 3
        # Verify default created_at DESC ordering
        for i in range(len(results) - 1):
            assert results[i].created_at >= results[i + 1].created_at

    async def test_order_by_with_filters(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test order_by combined with filters."""
        items = [
            SortableItemCreate(name="charlie", sort_order=3, priority=1),
            SortableItemCreate(name="alice", sort_order=1, priority=1),
            SortableItemCreate(name="bob", sort_order=2, priority=2),
        ]
        await service.bulk_create(db_session, items)

        results, count = await service.list(
            db_session, filters={"priority": 1}, order_by=["name"]
        )

        assert count == 2
        assert [r.name for r in results] == ["alice", "charlie"]

    async def test_order_by_with_pagination(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test order_by combined with pagination."""
        await self._create_test_items(db_session, service)

        # Get first page
        results, count = await service.list(
            db_session, order_by=["name"], offset=0, limit=2
        )

        assert count == 3  # Total count
        assert len(results) == 2  # Page size
        assert [r.name for r in results] == ["alice", "bob"]

        # Get second page
        results2, count2 = await service.list(
            db_session, order_by=["name"], offset=2, limit=2
        )

        assert count2 == 3
        assert len(results2) == 1
        assert [r.name for r in results2] == ["charlie"]

    async def test_order_by_created_at_desc(
        self, db_session: AsyncSession, service: SortableItemService
    ) -> None:
        """Test explicit ordering by created_at DESC."""
        await self._create_test_items(db_session, service)

        results, count = await service.list(db_session, order_by=["-created_at"])

        assert count == 3
        # Verify created_at is in descending order
        for i in range(len(results) - 1):
            assert results[i].created_at >= results[i + 1].created_at
