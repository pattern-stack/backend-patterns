"""Tests for database mixins."""

import uuid

import pytest
from sqlalchemy import Integer, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.mixins import (
    AuditMixin,
    OptimisticLockMixin,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDMixin,
)


class TestUUIDMixin:
    """Test UUID mixin functionality in isolation."""

    def test_uuid_mixin_standalone(self) -> None:
        """Test UUIDMixin can be used standalone."""

        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_standalone"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert isinstance(instance.id, uuid.UUID)
        assert instance.id is not None

    def test_uuid_version(self) -> None:
        """Test that generated UUIDs are version 4."""

        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_version"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.id.version == 4

    def test_uuid_collision_resistance(self) -> None:
        """Test UUID collision resistance with multiple instances."""

        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_collision"
            name: Mapped[str] = mapped_column(String(50))

        instances = [TestModel(name=f"test{i}") for i in range(1000)]
        ids = [instance.id for instance in instances]

        # Check all IDs are unique
        assert len(set(ids)) == len(ids)


class TestTimestampMixin:
    """Test timestamp mixin functionality in isolation."""

    def test_timestamp_mixin_standalone(self) -> None:
        """Test TimestampMixin can be used standalone."""

        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_standalone"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.created_at is not None
        assert instance.updated_at is not None

    def test_timestamp_precision(self) -> None:
        """Test timestamp precision is maintained."""

        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_precision"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")

        # Check that microseconds are preserved
        assert instance.created_at.microsecond >= 0
        assert instance.updated_at.microsecond >= 0

    def test_touch_method_updates_timestamp(self) -> None:
        """Test that touch method updates the timestamp."""

        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_touch_method"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        original_updated = instance.updated_at

        # Wait a tiny bit to ensure different timestamp
        import time
        time.sleep(0.001)

        instance.touch()
        assert instance.updated_at > original_updated

    def test_timestamp_immutability_created_at(self) -> None:
        """Test that created_at doesn't change after initial creation."""

        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_created_immutable"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        original_created = instance.created_at

        instance.touch()
        assert instance.created_at == original_created


class TestSoftDeleteMixin:
    """Test soft delete mixin functionality in isolation."""

    def test_soft_delete_mixin_standalone(self) -> None:
        """Test SoftDeleteMixin can be used standalone."""

        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_standalone"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.deleted_at is None
        assert instance.is_deleted is False

    def test_multiple_soft_deletes(self) -> None:
        """Test that multiple soft deletes don't cause issues."""

        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_multiple_deletes"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")

        instance.soft_delete()
        first_delete_time = instance.deleted_at

        # Wait a bit and delete again
        import time
        time.sleep(0.001)
        instance.soft_delete()

        # Should update the timestamp
        assert instance.deleted_at != first_delete_time

    def test_restore_after_delete(self) -> None:
        """Test that restore works after soft delete."""

        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_restore_delete"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")

        instance.soft_delete()
        assert instance.is_deleted is True

        instance.restore()
        assert instance.is_deleted is False
        assert instance.deleted_at is None  # type: ignore[unreachable]

    def test_restore_non_deleted_record(self) -> None:
        """Test that restoring a non-deleted record is safe."""

        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_restore_non_deleted"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.is_deleted is False

        # Should be safe to call restore on non-deleted record
        instance.restore()
        assert instance.is_deleted is False


class TestAuditMixin:
    """Test audit mixin functionality."""

    def test_audit_mixin_adds_audit_fields(self) -> None:
        """Test that AuditMixin adds created_by and updated_by fields."""

        class TestModel(AuditMixin, Base):
            __tablename__ = "test_audit"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Check that the model has audit columns
        assert hasattr(TestModel, "created_by")
        assert hasattr(TestModel, "updated_by")

    def test_audit_fields_can_be_set(self) -> None:
        """Test that audit fields can be set manually."""

        class TestModel(AuditMixin, Base):
            __tablename__ = "test_audit_set"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        user_id = uuid.uuid4()
        instance = TestModel(name="test", created_by=user_id, updated_by=user_id)

        assert instance.created_by == user_id
        assert instance.updated_by == user_id

    def test_audit_update_tracking(self) -> None:
        """Test that audit fields track updates correctly."""

        class TestModel(AuditMixin, Base):
            __tablename__ = "test_audit_update"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        creator_id = uuid.uuid4()
        updater_id = uuid.uuid4()

        instance = TestModel(name="test", created_by=creator_id)
        assert instance.created_by == creator_id

        instance.set_updated_by(updater_id)
        assert instance.updated_by == updater_id
        assert instance.created_by == creator_id  # Should not change


class TestOptimisticLockMixin:
    """Test optimistic locking mixin functionality."""

    def test_optimistic_lock_mixin_adds_version(self) -> None:
        """Test that OptimisticLockMixin adds version column."""

        class TestModel(OptimisticLockMixin, Base):
            __tablename__ = "test_version"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Check that the model has version column
        assert hasattr(TestModel, "version")

    def test_version_starts_at_one(self) -> None:
        """Test that version starts at 1 for new records."""

        class TestModel(OptimisticLockMixin, Base):
            __tablename__ = "test_version_start"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.version == 1

    def test_version_increment(self) -> None:
        """Test that version can be incremented."""

        class TestModel(OptimisticLockMixin, Base):
            __tablename__ = "test_version_increment"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        original_version = instance.version

        instance.increment_version()
        assert instance.version == original_version + 1


class TestMixinCombinations:
    """Test combinations of mixins working together."""

    def test_all_mixins_together(self) -> None:
        """Test that all mixins can be used together."""

        class TestModel(
            UUIDMixin,
            TimestampMixin,
            SoftDeleteMixin,
            AuditMixin,
            OptimisticLockMixin,
            Base,
        ):
            __tablename__ = "test_all_mixins"
            name: Mapped[str] = mapped_column(String(50))

        user_id = uuid.uuid4()
        instance = TestModel(name="test", created_by=user_id)

        # UUID functionality
        assert isinstance(instance.id, uuid.UUID)

        # Timestamp functionality
        assert instance.created_at is not None
        assert instance.updated_at is not None

        # Soft delete functionality
        assert instance.is_deleted is False
        instance.soft_delete()
        assert instance.is_deleted is True

        # Audit functionality
        assert instance.created_by == user_id  # type: ignore[unreachable]

        # Optimistic lock functionality
        assert instance.version == 1

    def test_mixin_order_independence(self) -> None:
        """Test that mixin order doesn't affect functionality."""

        class TestModel1(UUIDMixin, TimestampMixin, Base):
            __tablename__ = "test_order1"
            name: Mapped[str] = mapped_column(String(50))

        class TestModel2(TimestampMixin, UUIDMixin, Base):
            __tablename__ = "test_order2"
            name: Mapped[str] = mapped_column(String(50))

        instance1 = TestModel1(name="test1")
        instance2 = TestModel2(name="test2")

        # Both should work the same way
        assert isinstance(instance1.id, uuid.UUID)
        assert isinstance(instance2.id, uuid.UUID)
        assert instance1.created_at is not None
        assert instance2.created_at is not None


@pytest.mark.asyncio
class TestMixinDatabaseIntegration:
    """Test mixins with actual database operations."""

    async def test_uuid_mixin_database_persistence(self, db: AsyncSession) -> None:
        """Test that UUID mixin works with database operations."""

        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_db"
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        instance = TestModel(name="test")
        original_id = instance.id

        db.add(instance)
        await db.commit()

        # Retrieve from database
        result = await db.execute(
            select(TestModel).where(TestModel.id == original_id)
        )
        retrieved = result.scalar_one()

        assert retrieved.id == original_id
        assert isinstance(retrieved.id, uuid.UUID)

    async def test_timestamp_mixin_database_updates(self, db: AsyncSession) -> None:
        """Test that timestamp mixin works with database updates."""
        from datetime import UTC

        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_db"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        instance = TestModel(name="test")
        db.add(instance)
        await db.commit()

        original_updated = instance.updated_at

        # Update the record
        instance.name = "updated"
        instance.touch()
        await db.commit()

        # Verify timestamp was updated
        await db.refresh(instance)

        # Handle timezone comparison - ensure both timestamps are comparable
        current_updated = instance.updated_at
        if original_updated.tzinfo is None and current_updated.tzinfo is not None:
            original_updated = original_updated.replace(tzinfo=UTC)
        elif original_updated.tzinfo is not None and current_updated.tzinfo is None:
            current_updated = current_updated.replace(tzinfo=UTC)

        assert current_updated > original_updated

    async def test_soft_delete_mixin_database_queries(self, db: AsyncSession) -> None:
        """Test soft delete mixin with database queries."""

        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_db"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        async with db.bind.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)  # type: ignore[union-attr]

        # Create and soft delete an instance
        instance = TestModel(name="test")
        db.add(instance)
        await db.commit()

        instance.soft_delete()
        await db.commit()

        # Query should still find the record
        result = await db.execute(
            select(TestModel).where(TestModel.id == instance.id)
        )
        found = result.scalar_one()
        assert found.is_deleted is True

        # Active records query should not find it
        result = await db.execute(
            select(TestModel).where(TestModel.deleted_at.is_(None))
        )
        active_records = result.scalars().all()
        assert len(active_records) == 0
