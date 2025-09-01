"""Tests for BaseService bulk operations."""

import pytest
from pydantic import BaseModel as PydanticModel
from sqlalchemy import String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.models import BaseModel as ORMBaseModel
from pattern_stack.atoms.patterns.services import BaseService
from pattern_stack.testing.base import BaseServiceTest


class Item(ORMBaseModel):
    """Simple model for bulk operation tests."""

    __tablename__ = "test_items"

    name: Mapped[str] = mapped_column(String(100), nullable=False)


class ItemCreate(PydanticModel):
    """Schema for creating an item."""

    name: str


class ItemUpdate(PydanticModel):
    """Schema for updating an item."""

    name: str | None = None


class ItemService(BaseService[Item, ItemCreate, ItemUpdate]):
    """Service for Item model using BaseService."""

    model = Item


class TestBaseServiceBulk(BaseServiceTest):
    """Test suite for bulk operations in BaseService."""

    @pytest.fixture
    def service(self) -> ItemService:
        """Provide ItemService instance."""

        return ItemService()

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_bulk_create(
        self, db_session: AsyncSession, service: ItemService
    ) -> None:
        """Bulk create multiple items."""

        items = [ItemCreate(name="one"), ItemCreate(name="two")]
        created = await service.bulk_create(db_session, items)

        assert len(created) == 2
        for obj in created:
            await self.assert_db_object_exists(db_session, Item, id=obj.id)

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_bulk_update(
        self, db_session: AsyncSession, service: ItemService
    ) -> None:
        """Bulk update multiple items."""

        created = await service.bulk_create(
            db_session, [ItemCreate(name="one"), ItemCreate(name="two")]
        )
        updates = [(obj.id, ItemUpdate(name=f"{obj.name}-updated")) for obj in created]
        updated = await service.bulk_update(db_session, updates)

        for obj in updated:
            assert obj.name.endswith("-updated")
            await self.assert_db_object_exists(db_session, Item, id=obj.id)

    @pytest.mark.integration
    @pytest.mark.postgres
    async def test_bulk_delete(
        self, db_session: AsyncSession, service: ItemService
    ) -> None:
        """Bulk delete multiple items using soft delete."""

        created = await service.bulk_create(
            db_session, [ItemCreate(name="one"), ItemCreate(name="two")]
        )
        ids = [obj.id for obj in created]

        deleted = await service.bulk_delete(db_session, ids)

        assert deleted == len(ids)
        for obj_id in ids:
            obj = await service.get(db_session, obj_id)
            assert obj is not None
            assert obj.deleted_at is not None
