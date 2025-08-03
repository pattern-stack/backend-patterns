"""Tests for data models and base classes."""

import uuid
from datetime import datetime, timezone
from typing import Any

import pytest
from sqlalchemy import Integer, String, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.data.models import (
    BaseModel,
    SoftDeleteMixin,
    TimestampMixin,
    UUIDMixin,
)


class TestUUIDMixin:
    """Test UUID mixin functionality."""

    def test_uuid_mixin_adds_id_column(self) -> None:
        """Test that UUIDMixin adds a UUID id column."""
        
        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid"
            name: Mapped[str] = mapped_column(String(50))

        # Check that the model has an 'id' column
        assert hasattr(TestModel, "id")
        # Note: With Mapped columns, type checking is handled differently
        assert TestModel.id.property.columns[0].type.python_type == uuid.UUID
        assert TestModel.id.property.columns[0].primary_key is True

    def test_uuid_auto_generation(self) -> None:
        """Test that UUID is automatically generated."""
        
        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_gen"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.id is not None
        assert isinstance(instance.id, uuid.UUID)

    def test_uuid_can_be_set_manually(self) -> None:
        """Test that UUID can be set manually."""
        
        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_manual"
            name: Mapped[str] = mapped_column(String(50))

        custom_id = uuid.uuid4()
        instance = TestModel(id=custom_id, name="test")
        assert instance.id == custom_id

    def test_uuid_uniqueness(self) -> None:
        """Test that generated UUIDs are unique."""
        
        class TestModel(UUIDMixin, Base):
            __tablename__ = "test_uuid_unique"
            name: Mapped[str] = mapped_column(String(50))

        instance1 = TestModel(name="test1")
        instance2 = TestModel(name="test2")
        
        assert instance1.id != instance2.id


class TestTimestampMixin:
    """Test timestamp mixin functionality."""

    def test_timestamp_mixin_adds_columns(self) -> None:
        """Test that TimestampMixin adds created_at and updated_at columns."""
        
        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Check that the model has timestamp columns
        assert hasattr(TestModel, "created_at")
        assert hasattr(TestModel, "updated_at")

    def test_timestamp_auto_generation(self) -> None:
        """Test that timestamps are automatically generated."""
        
        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_gen"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.created_at is not None
        assert instance.updated_at is not None
        assert isinstance(instance.created_at, datetime)
        assert isinstance(instance.updated_at, datetime)

    def test_timestamp_timezone_awareness(self) -> None:
        """Test that timestamps are timezone-aware UTC."""
        
        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_tz"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.created_at.tzinfo == timezone.utc
        assert instance.updated_at.tzinfo == timezone.utc

    def test_updated_at_changes_on_modification(self) -> None:
        """Test that updated_at is updated when the model is modified."""
        
        class TestModel(TimestampMixin, Base):
            __tablename__ = "test_timestamp_update"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        original_updated_at = instance.updated_at
        
        # Simulate modification
        instance.name = "updated"
        instance.touch()  # This should update the updated_at timestamp
        
        assert instance.updated_at > original_updated_at


class TestSoftDeleteMixin:
    """Test soft delete mixin functionality."""

    def test_soft_delete_mixin_adds_column(self) -> None:
        """Test that SoftDeleteMixin adds deleted_at column."""
        
        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        # Check that the model has deleted_at column
        assert hasattr(TestModel, "deleted_at")

    def test_initial_deleted_at_is_none(self) -> None:
        """Test that deleted_at is initially None."""
        
        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_init"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.deleted_at is None

    def test_is_deleted_property(self) -> None:
        """Test the is_deleted property."""
        
        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_prop"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.is_deleted is False
        
        instance.soft_delete()
        assert instance.is_deleted is True

    def test_soft_delete_method(self) -> None:
        """Test the soft_delete method."""
        
        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_method"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        assert instance.deleted_at is None
        
        instance.soft_delete()
        assert instance.deleted_at is not None
        assert isinstance(instance.deleted_at, datetime)
        assert instance.deleted_at.tzinfo == timezone.utc

    def test_restore_method(self) -> None:
        """Test the restore method."""
        
        class TestModel(SoftDeleteMixin, Base):
            __tablename__ = "test_soft_delete_restore"
            id: Mapped[int] = mapped_column(Integer, primary_key=True)
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        instance.soft_delete()
        assert instance.is_deleted is True
        
        instance.restore()
        assert instance.is_deleted is False
        assert instance.deleted_at is None


class TestBaseModel:
    """Test base model functionality."""

    def test_base_model_combines_all_mixins(self) -> None:
        """Test that BaseModel includes all standard mixins."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_base_model"
            name: Mapped[str] = mapped_column(String(50))

        # Check that all mixin features are present
        assert hasattr(TestModel, "id")  # From UUIDMixin
        assert hasattr(TestModel, "created_at")  # From TimestampMixin
        assert hasattr(TestModel, "updated_at")  # From TimestampMixin
        assert hasattr(TestModel, "deleted_at")  # From SoftDeleteMixin

    def test_base_model_full_functionality(self) -> None:
        """Test that BaseModel provides full functionality."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_base_full"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        
        # UUID functionality
        assert instance.id is not None
        assert isinstance(instance.id, uuid.UUID)
        
        # Timestamp functionality
        assert instance.created_at is not None
        assert instance.updated_at is not None
        
        # Soft delete functionality
        assert instance.is_deleted is False
        instance.soft_delete()
        assert instance.is_deleted is True
        instance.restore()
        assert instance.is_deleted is False

    def test_repr_method(self) -> None:
        """Test the __repr__ method."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_repr"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        repr_str = repr(instance)
        
        assert "TestModel" in repr_str
        assert str(instance.id) in repr_str

    def test_str_method(self) -> None:
        """Test the __str__ method."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_str"
            name: Mapped[str] = mapped_column(String(50))

        instance = TestModel(name="test")
        str_repr = str(instance)
        
        assert "TestModel" in str_repr
        assert str(instance.id) in str_repr


@pytest.mark.asyncio
class TestDatabaseIntegration:
    """Test database integration with models."""

    async def test_model_crud_operations(self, db: AsyncSession) -> None:
        """Test basic CRUD operations with models."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_crud"
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        from pattern_stack.atoms.data.database import Base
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
        
        # Soft delete
        updated.soft_delete()
        await db.commit()
        
        # Verify soft delete
        result = await db.execute(
            select(TestModel).where(TestModel.id == instance.id)
        )
        deleted = result.scalar_one()
        assert deleted.is_deleted is True

    async def test_query_filtering_with_soft_delete(self, db: AsyncSession) -> None:
        """Test querying with soft delete filtering."""
        
        class TestModel(BaseModel):
            __tablename__ = "test_filter"
            name: Mapped[str] = mapped_column(String(50))

        # Ensure table exists
        from pattern_stack.atoms.data.database import Base
        async with db.bind.begin() as conn:  # type: ignore[attr-defined]
            await conn.run_sync(Base.metadata.create_all)

        # Create test data
        active_instance = TestModel(name="active")
        deleted_instance = TestModel(name="deleted")
        deleted_instance.soft_delete()
        
        db.add_all([active_instance, deleted_instance])
        await db.commit()
        
        # Query all records
        result = await db.execute(select(TestModel))
        all_records = result.scalars().all()
        assert len(all_records) == 2
        
        # Query only active records
        result = await db.execute(
            select(TestModel).where(TestModel.deleted_at.is_(None))
        )
        active_records = result.scalars().all()
        assert len(active_records) == 1
        assert active_records[0].name == "active"
        
        # Query only deleted records
        result = await db.execute(
            select(TestModel).where(TestModel.deleted_at.is_not(None))
        )
        deleted_records = result.scalars().all()
        assert len(deleted_records) == 1
        assert deleted_records[0].name == "deleted"