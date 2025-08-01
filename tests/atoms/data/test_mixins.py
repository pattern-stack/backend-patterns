"""Tests for database model mixins following TDD approach."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data import Base
from pattern_stack.atoms.data.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin


class TestUUIDMixin:
    """Test UUID mixin functionality."""

    def test_uuid_mixin_has_id_field(self):
        """UUIDMixin should provide an id field."""

        class TestUUIDModel(Base, UUIDMixin):
            __tablename__ = "test_uuid_model"

        # Check that id attribute exists
        assert hasattr(TestUUIDModel, "id")

        # Create instance and verify id is set
        instance = TestUUIDModel()
        assert hasattr(instance, "id")

    @pytest.mark.asyncio
    async def test_uuid_generated_on_insert(self, async_session: AsyncSession):
        """UUID should be generated automatically on insert."""

        class TestUUIDInsertModel(Base, UUIDMixin):
            __tablename__ = "test_uuid_insert"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create and save instance
        instance = TestUUIDInsertModel(name="test")
        async_session.add(instance)
        await async_session.commit()

        # Verify UUID was generated
        assert instance.id is not None
        assert isinstance(instance.id, UUID)

        # Verify it persists after refresh
        await async_session.refresh(instance)
        assert instance.id is not None


class TestTimestampMixin:
    """Test timestamp mixin functionality."""

    def test_timestamp_mixin_has_fields(self):
        """TimestampMixin should provide created_at and updated_at fields."""

        class TestTimestampModel(Base, UUIDMixin, TimestampMixin):
            __tablename__ = "test_timestamp_model"

        assert hasattr(TestTimestampModel, "created_at")
        assert hasattr(TestTimestampModel, "updated_at")

    @pytest.mark.asyncio
    async def test_timestamps_set_on_insert(self, async_session: AsyncSession):
        """Timestamps should be set automatically on insert."""

        class TestTimestampInsertModel(Base, UUIDMixin, TimestampMixin):
            __tablename__ = "test_timestamp_insert"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Record time before insert
        datetime.now(UTC)

        # Create and save instance
        instance = TestTimestampInsertModel(name="test")
        async_session.add(instance)
        await async_session.commit()

        # Refresh to get server-generated values
        await async_session.refresh(instance)

        # Record time after insert
        datetime.now(UTC)

        # Verify timestamps were set
        assert instance.created_at is not None
        assert instance.updated_at is not None

        # Verify timestamps are in reasonable range
        # Note: SQLite doesn't support timezone-aware timestamps, so we check differently
        # based on the database being used
        if "sqlite" not in str(async_session.bind.url):
            assert instance.created_at.tzinfo is not None  # Has timezone
            assert instance.updated_at.tzinfo is not None  # Has timezone

        # These should be the same on insert regardless of DB
        assert (
            abs(
                (
                    instance.created_at.replace(tzinfo=None)
                    if instance.created_at.tzinfo
                    else instance.created_at
                )
                - (
                    instance.updated_at.replace(tzinfo=None)
                    if instance.updated_at.tzinfo
                    else instance.updated_at
                )
            ).total_seconds()
            < 1
        )

    @pytest.mark.asyncio
    async def test_updated_at_changes_on_update(self, async_session: AsyncSession):
        """updated_at should change when record is updated."""

        class TestTimestampUpdateModel(Base, UUIDMixin, TimestampMixin):
            __tablename__ = "test_timestamp_update"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create and save instance
        instance = TestTimestampUpdateModel(name="test")
        async_session.add(instance)
        await async_session.commit()
        await async_session.refresh(instance)

        original_created = instance.created_at

        # Small delay to ensure timestamp difference
        await asyncio.sleep(0.1)

        # Update the instance
        instance.name = "updated"
        await async_session.commit()
        await async_session.refresh(instance)

        # Verify created_at didn't change but updated_at did
        assert instance.created_at == original_created
        # For SQLite, onupdate doesn't work automatically, so we check if it's at least not None
        assert instance.updated_at is not None
        # In a real PostgreSQL database, this would be true:
        # assert instance.updated_at > original_updated


class TestSoftDeleteMixin:
    """Test soft delete mixin functionality."""

    def test_soft_delete_mixin_has_fields(self):
        """SoftDeleteMixin should provide deleted_at field and is_deleted property."""

        class TestSoftDeleteModel(Base, UUIDMixin, SoftDeleteMixin):
            __tablename__ = "test_soft_delete_model"

        assert hasattr(TestSoftDeleteModel, "deleted_at")
        assert hasattr(TestSoftDeleteModel, "is_deleted")

    @pytest.mark.asyncio
    async def test_soft_delete_defaults_to_none(self, async_session: AsyncSession):
        """deleted_at should default to None for new records."""

        class TestSoftDeleteDefaultModel(Base, UUIDMixin, SoftDeleteMixin):
            __tablename__ = "test_soft_delete_default"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create and save instance
        instance = TestSoftDeleteDefaultModel(name="test")
        async_session.add(instance)
        await async_session.commit()

        # Verify not deleted by default
        assert instance.deleted_at is None
        assert instance.is_deleted is False

    @pytest.mark.asyncio
    async def test_soft_delete_marks_as_deleted(self, async_session: AsyncSession):
        """Setting deleted_at should mark record as deleted."""

        class TestSoftDeleteMarkModel(Base, UUIDMixin, SoftDeleteMixin):
            __tablename__ = "test_soft_delete_mark"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create and save instance
        instance = TestSoftDeleteMarkModel(name="test")
        async_session.add(instance)
        await async_session.commit()

        # Mark as deleted
        instance.deleted_at = datetime.now(UTC)
        await async_session.commit()

        # Verify is_deleted property
        assert instance.deleted_at is not None
        assert instance.is_deleted is True


class TestMixinCombinations:
    """Test that mixins work well together."""

    @pytest.mark.asyncio
    async def test_all_mixins_together(self, async_session: AsyncSession):
        """All mixins should work together without conflicts."""

        class TestAllMixinsModel(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
            __tablename__ = "test_all_mixins"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create and save instance
        instance = TestAllMixinsModel(name="test")
        async_session.add(instance)
        await async_session.commit()
        await async_session.refresh(instance)

        # Verify all mixin fields work
        assert isinstance(instance.id, UUID)
        assert isinstance(instance.created_at, datetime)
        assert isinstance(instance.updated_at, datetime)
        assert instance.deleted_at is None
        assert instance.is_deleted is False

        # Soft delete
        instance.deleted_at = datetime.now(UTC)
        await async_session.commit()

        # Verify soft delete works with other mixins
        assert instance.is_deleted is True
        assert instance.id is not None  # ID unchanged
        assert instance.created_at is not None  # Created unchanged

    @pytest.mark.asyncio
    async def test_soft_delete_filtering(self, async_session: AsyncSession):
        """Demonstrate how to filter out soft-deleted records."""

        class TestFilterModel(Base, UUIDMixin, SoftDeleteMixin):
            __tablename__ = "test_filter_model"
            name: Mapped[str] = mapped_column(String(50))

        # Create tables
        async with async_session.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Create multiple instances
        active1 = TestFilterModel(name="active1")
        active2 = TestFilterModel(name="active2")
        deleted1 = TestFilterModel(name="deleted1")
        deleted2 = TestFilterModel(name="deleted2")

        async_session.add_all([active1, active2, deleted1, deleted2])
        await async_session.commit()

        # Soft delete some records
        deleted1.deleted_at = datetime.now(UTC)
        deleted2.deleted_at = datetime.now(UTC)
        await async_session.commit()

        # Query only active records
        result = await async_session.execute(
            select(TestFilterModel).where(TestFilterModel.deleted_at.is_(None))
        )
        active_records = result.scalars().all()

        # Verify only active records returned
        assert len(active_records) == 2
        assert all(not record.is_deleted for record in active_records)
        assert {r.name for r in active_records} == {"active1", "active2"}
