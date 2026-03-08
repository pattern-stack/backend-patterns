"""Tests for EventService data resolution (Pydantic model, dict, kwargs).

Validates that create() and update() accept Pydantic BaseModel instances,
dicts, and **kwargs -- and that all forms are backward compatible.
"""

from typing import ClassVar
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.event import EventPattern
from pattern_stack.atoms.patterns.event_services import EventService
from pattern_stack.atoms.shared.events.types import EventCategory


class SampleEntity(EventPattern):
    """Test entity for data resolution tests."""

    __tablename__ = "test_data_resolution_entities"

    class Pattern:
        entity = "test_data_resolution_entity"
        reference_prefix = "DR"
        states: ClassVar[dict] = {
            "pending": ["active"],
            "active": [],
        }
        event_behavior: ClassVar[dict] = {
            EventCategory.STATE: {"persist": True, "broadcast": True}
        }


class SampleCreateSchema(BaseModel):
    """Pydantic schema for creating a SampleEntity."""

    state: str = "pending"
    reference_number: str = "DR-001"


class SampleUpdateSchema(BaseModel):
    """Pydantic schema for updating a SampleEntity."""

    state: str | None = None
    reference_number: str | None = None


class TestResolveData:
    """Unit tests for the _resolve_data static method."""

    def test_resolve_pydantic_model(self):
        schema = SampleCreateSchema(state="pending", reference_number="DR-001")
        result = EventService._resolve_data(schema, {})
        assert result == {"state": "pending", "reference_number": "DR-001"}

    def test_resolve_pydantic_model_excludes_none(self):
        schema = SampleUpdateSchema(state="active")
        result = EventService._resolve_data(schema, {})
        assert result == {"state": "active"}
        assert "reference_number" not in result

    def test_resolve_dict(self):
        result = EventService._resolve_data({"state": "pending"}, {})
        assert result == {"state": "pending"}

    def test_resolve_none_uses_kwargs(self):
        result = EventService._resolve_data(None, {"state": "pending"})
        assert result == {"state": "pending"}

    def test_resolve_pydantic_model_merged_with_kwargs(self):
        schema = SampleCreateSchema(state="pending", reference_number="DR-001")
        result = EventService._resolve_data(schema, {"extra": "value"})
        assert result == {
            "state": "pending",
            "reference_number": "DR-001",
            "extra": "value",
        }

    def test_resolve_kwargs_override_model(self):
        schema = SampleCreateSchema(state="pending", reference_number="DR-001")
        result = EventService._resolve_data(schema, {"state": "overridden"})
        assert result["state"] == "overridden"

    def test_resolve_invalid_type_raises(self):
        with pytest.raises(TypeError, match="got int"):
            EventService._resolve_data(42, {})


class TestCreateWithPydanticModel:
    """Test EventService.create() with Pydantic model input."""

    @pytest.mark.asyncio
    async def test_create_with_pydantic_model(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)

        schema = SampleCreateSchema(state="pending", reference_number="DR-100")

        with patch.object(
            SampleEntity, "ensure_reference_number", new_callable=AsyncMock
        ):
            mock_instance = MagicMock(spec=SampleEntity)
            with patch.object(
                service, "model", return_value=mock_instance
            ) as mock_model:
                await service.create(db, schema)

                mock_model.assert_called_once_with(
                    state="pending", reference_number="DR-100"
                )
                db.add.assert_called_once_with(mock_instance)
                db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_with_dict(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)

        data = {"state": "pending", "reference_number": "DR-200"}

        mock_instance = MagicMock(spec=SampleEntity)
        with patch.object(service, "model", return_value=mock_instance) as mock_model:
            await service.create(db, data)

            mock_model.assert_called_once_with(
                state="pending", reference_number="DR-200"
            )
            db.add.assert_called_once_with(mock_instance)

    @pytest.mark.asyncio
    async def test_create_with_kwargs_backward_compatible(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)

        mock_instance = MagicMock(spec=SampleEntity)
        with patch.object(service, "model", return_value=mock_instance) as mock_model:
            await service.create(
                db, state="pending", reference_number="DR-300"
            )

            mock_model.assert_called_once_with(
                state="pending", reference_number="DR-300"
            )
            db.add.assert_called_once_with(mock_instance)


class TestUpdateWithPydanticModel:
    """Test EventService.update() with Pydantic model input."""

    @pytest.mark.asyncio
    async def test_update_with_pydantic_model(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleEntity)
        entity.id = entity_id
        entity.state = "pending"

        schema = SampleUpdateSchema(state="active")

        with patch.object(service, "get", return_value=entity):
            result = await service.update(db, entity_id, schema)

            assert result is entity
            entity.__setattr__("state", "active")
            db.commit.assert_called_once()
            db.refresh.assert_called_once_with(entity)

    @pytest.mark.asyncio
    async def test_update_with_kwargs_backward_compatible(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleEntity)
        entity.id = entity_id
        entity.state = "pending"

        with patch.object(service, "get", return_value=entity):
            result = await service.update(db, entity_id, state="active")

            assert result is entity
            db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_with_dict(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)
        entity_id = uuid4()

        entity = MagicMock(spec=SampleEntity)
        entity.id = entity_id
        entity.state = "pending"

        with patch.object(service, "get", return_value=entity):
            result = await service.update(db, entity_id, {"state": "active"})

            assert result is entity
            db.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_not_found_returns_none(self):
        service = EventService(SampleEntity)
        db = AsyncMock(spec=AsyncSession)

        schema = SampleUpdateSchema(state="active")

        with patch.object(service, "get", return_value=None):
            result = await service.update(db, uuid4(), schema)
            assert result is None
