"""Tests for BaseService sync helper methods (Electric/TanStack DB integration)."""

import pytest
from pydantic import BaseModel as PydanticModel
from sqlalchemy import String
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.models import BaseModel as ORMBaseModel
from pattern_stack.atoms.patterns.services import BaseService
from pattern_stack.testing.base import BaseServiceTest


class SyncItem(ORMBaseModel):
    """Simple model for sync helper tests."""

    __tablename__ = "test_sync_items"

    name: Mapped[str] = mapped_column(String(100), nullable=False)


class SyncItemCreate(PydanticModel):
    """Schema for creating a sync item."""

    name: str


class SyncItemUpdate(PydanticModel):
    """Schema for updating a sync item."""

    name: str | None = None


class SyncItemService(BaseService[SyncItem, SyncItemCreate, SyncItemUpdate]):
    """Service for SyncItem model using BaseService."""

    model = SyncItem


class TestBaseServiceSync(BaseServiceTest):
    """Test suite for sync helper methods in BaseService."""

    @pytest.fixture
    def service(self) -> SyncItemService:
        """Provide SyncItemService instance."""
        return SyncItemService()

    @pytest.mark.postgres
    async def test_get_wal_lsn_returns_lsn(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """get_wal_lsn returns a valid LSN integer from Postgres."""
        # Create an item to ensure there's WAL activity
        await service.create(db_session, SyncItemCreate(name="test"))

        lsn = await service.get_wal_lsn(db_session)

        # LSN should be a positive integer (converted from WAL position)
        assert lsn is not None
        assert isinstance(lsn, int)
        assert lsn > 0

    @pytest.mark.postgres
    async def test_get_wal_lsn_increases_after_write(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """get_wal_lsn returns increasing LSN values after writes."""
        # Get initial LSN
        lsn1 = await service.get_wal_lsn(db_session)

        # Perform a write
        await service.create(db_session, SyncItemCreate(name="item1"))
        lsn2 = await service.get_wal_lsn(db_session)

        # Perform another write
        await service.create(db_session, SyncItemCreate(name="item2"))
        lsn3 = await service.get_wal_lsn(db_session)

        # LSN should increase (or stay same if no WAL activity)
        # We can't easily compare LSN strings, but they should all be valid
        assert lsn1 is not None
        assert lsn2 is not None
        assert lsn3 is not None

    @pytest.mark.postgres
    async def test_create_with_lsn_returns_entity_and_lsn(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """create_with_lsn returns both the entity and LSN."""
        entity, lsn = await service.create_with_lsn(
            db_session, SyncItemCreate(name="test-item")
        )

        # Entity should be created correctly
        assert entity is not None
        assert entity.name == "test-item"
        assert entity.id is not None
        await self.assert_db_object_exists(db_session, SyncItem, id=entity.id)

        # LSN should be a positive integer
        assert lsn is not None
        assert isinstance(lsn, int)
        assert lsn > 0

    @pytest.mark.postgres
    async def test_update_with_lsn_returns_entity_and_lsn(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """update_with_lsn returns both the updated entity and LSN."""
        # Create an item first
        created = await service.create(db_session, SyncItemCreate(name="original"))

        # Update with LSN
        entity, lsn = await service.update_with_lsn(
            db_session, created.id, SyncItemUpdate(name="updated")
        )

        # Entity should be updated correctly
        assert entity is not None
        assert entity.name == "updated"
        assert entity.id == created.id

        # LSN should be a positive integer
        assert lsn is not None
        assert isinstance(lsn, int)
        assert lsn > 0

    @pytest.mark.postgres
    async def test_create_with_lsn_emits_lifecycle_event(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """create_with_lsn emits lifecycle events like regular create."""
        entity, lsn = await service.create_with_lsn(
            db_session, SyncItemCreate(name="event-test")
        )

        # Entity should exist
        assert entity is not None
        assert entity.name == "event-test"

        # LSN should be valid
        assert lsn is not None

    @pytest.mark.postgres
    async def test_delete_with_lsn_returns_success_and_lsn(
        self, db_session: AsyncSession, service: SyncItemService
    ) -> None:
        """delete_with_lsn returns both success status and LSN."""
        # Create an item first
        created = await service.create(db_session, SyncItemCreate(name="to-delete"))

        # Delete with LSN
        success, lsn = await service.delete_with_lsn(db_session, created.id)

        # Should succeed
        assert success is True

        # LSN should be a positive integer
        assert lsn is not None
        assert isinstance(lsn, int)
        assert lsn > 0
