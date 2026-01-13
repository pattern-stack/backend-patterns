"""Tests for ProviderState and StateMapping models."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping


@pytest.mark.asyncio
class TestProviderState:
    """Tests for ProviderState model operations."""

    async def test_create_provider_state(self, db, provider_state_data):
        """Can create a provider state."""
        state = ProviderState(**provider_state_data)
        db.add(state)
        await db.flush()

        assert state.id is not None
        assert state.provider == "linear"
        assert state.entity_type == "tasks"
        assert state.remote_name == "In Progress"
        assert state.is_active is True
        assert state.created_at is not None

    async def test_provider_state_with_all_fields(self, db):
        """Provider state stores all optional fields."""
        now = datetime.now(UTC)
        state = ProviderState(
            provider="jira",
            entity_type="issues",
            remote_id="10001",
            remote_name="In Progress",
            remote_type="TODO",
            remote_color="#0066FF",
            remote_position=3,
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        assert state.remote_type == "TODO"
        assert state.remote_color == "#0066FF"
        assert state.remote_position == 3

    async def test_provider_state_unique_constraint(self, db):
        """Cannot create duplicate provider states for same provider/entity/remote_id."""
        now = datetime.now(UTC)
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_123",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state1)
        await db.flush()

        # Try to create another state with same provider/entity_type/remote_id
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_123",
            remote_name="Different Name",  # Different name, same ID
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state2)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_different_providers_can_have_same_remote_id(self, db):
        """Different providers can use the same remote_id."""
        now = datetime.now(UTC)
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_123",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="jira",  # Different provider
            entity_type="tasks",
            remote_id="state_123",  # Same remote_id
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )

        db.add_all([state1, state2])
        await db.flush()

        assert state1.id != state2.id

    async def test_same_provider_different_entity_types(self, db):
        """Same provider can have same remote_id for different entity types."""
        now = datetime.now(UTC)
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_123",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="linear",
            entity_type="projects",  # Different entity type
            remote_id="state_123",  # Same remote_id
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )

        db.add_all([state1, state2])
        await db.flush()

        assert state1.id != state2.id

    async def test_provider_state_inactive(self, db):
        """Provider state can be marked inactive."""
        now = datetime.now(UTC)
        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_old",
            remote_name="Old Status",
            is_active=False,
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
        )
        db.add(state)
        await db.flush()

        assert state.is_active is False
        assert state.removed_at is not None

    async def test_query_active_states(self, db):
        """Can query only active states."""
        now = datetime.now(UTC)
        active = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_active",
            remote_name="Active State",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        inactive = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_inactive",
            remote_name="Inactive State",
            is_active=False,
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
        )
        db.add_all([active, inactive])
        await db.flush()

        stmt = select(ProviderState).where(
            ProviderState.provider == "linear",
            ProviderState.is_active == True,  # noqa: E712
        )
        result = await db.execute(stmt)
        states = result.scalars().all()

        assert len(states) == 1
        assert states[0].remote_name == "Active State"

    async def test_provider_state_repr(self, db, provider_state):
        """Provider state has useful repr."""
        repr_str = repr(provider_state)
        assert "ProviderState" in repr_str
        assert "linear" in repr_str
        assert "tasks" in repr_str
        assert "In Progress" in repr_str


@pytest.mark.asyncio
class TestStateMapping:
    """Tests for StateMapping model operations."""

    async def test_create_state_mapping(self, db, provider_state):
        """Can create a state mapping."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            direction="both",
            is_default=False,
            mapped_by="user",
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)
        await db.flush()

        assert mapping.id is not None
        assert mapping.local_state == "active"
        assert mapping.direction == "both"
        assert mapping.local_field == "status"  # default

    async def test_state_mapping_defaults(self, db, provider_state):
        """State mapping has expected defaults."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="done",
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)
        await db.flush()

        assert mapping.direction == "both"
        assert mapping.is_default is False
        assert mapping.mapped_by == "system"
        assert mapping.local_field == "status"

    async def test_state_mapping_with_direction(self, db, provider_state):
        """State mapping respects direction setting."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="draft",
            direction="inbound",
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)
        await db.flush()

        assert mapping.direction == "inbound"

    async def test_state_mapping_is_default(self, db, provider_state):
        """State mapping can be marked as default."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            is_default=True,
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)
        await db.flush()

        assert mapping.is_default is True

    async def test_state_mapping_relationship_to_provider_state(
        self, db, provider_state
    ):
        """State mapping has relationship to provider state."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)
        await db.flush()

        # Access the relationship
        assert mapping.provider_state is not None
        assert mapping.provider_state.id == provider_state.id
        assert mapping.provider_state.remote_name == "In Progress"

    async def test_provider_state_has_mappings_relationship(self, db, provider_state):
        """Provider state has relationship to mappings."""
        mapping1 = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            direction="inbound",
            mapped_at=datetime.now(UTC),
        )
        mapping2 = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            direction="outbound",
            mapped_at=datetime.now(UTC),
        )
        db.add_all([mapping1, mapping2])
        await db.flush()

        # Refresh to load relationships
        await db.refresh(provider_state)

        assert len(provider_state.mappings) == 2

    async def test_state_mapping_cascade_delete(self, db):
        """Deleting provider state cascades to mappings."""
        now = datetime.now(UTC)
        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_cascade",
            remote_name="Cascade Test",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = StateMapping(
            provider_state_id=state.id,
            local_state="active",
            mapped_at=now,
        )
        db.add(mapping)
        await db.flush()

        mapping_id = mapping.id

        # Delete the provider state
        await db.delete(state)
        await db.flush()

        # Mapping should also be deleted
        stmt = select(StateMapping).where(StateMapping.id == mapping_id)
        result = await db.execute(stmt)
        found = result.scalar_one_or_none()
        assert found is None

    async def test_state_mapping_repr(self, db, state_mapping):
        """State mapping has useful repr."""
        repr_str = repr(state_mapping)
        assert "StateMapping" in repr_str
        assert "active" in repr_str
        assert "both" in repr_str

    async def test_multiple_mappings_same_local_state(self, db, provider_state):
        """Multiple provider states can map to the same local state."""
        now = datetime.now(UTC)

        # Create second provider state
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_doing",
            remote_name="Doing",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state2)
        await db.flush()

        # Both map to "active"
        mapping1 = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            mapped_at=now,
        )
        mapping2 = StateMapping(
            provider_state_id=state2.id,
            local_state="active",
            mapped_at=now,
        )

        db.add_all([mapping1, mapping2])
        await db.flush()

        assert mapping1.id != mapping2.id
        assert mapping1.local_state == mapping2.local_state == "active"

    async def test_query_by_local_state(self, db, provider_state):
        """Can query mappings by local state."""
        now = datetime.now(UTC)

        mapping_active = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            mapped_at=now,
        )

        # Create another state and mapping
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_done",
            remote_name="Done",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state2)
        await db.flush()

        mapping_done = StateMapping(
            provider_state_id=state2.id,
            local_state="done",
            mapped_at=now,
        )

        db.add_all([mapping_active, mapping_done])
        await db.flush()

        # Query by local state
        stmt = select(StateMapping).where(StateMapping.local_state == "active")
        result = await db.execute(stmt)
        mappings = result.scalars().all()

        assert len(mappings) == 1
        assert mappings[0].local_state == "active"

    async def test_invalid_direction_rejected(self, db, provider_state):
        """Invalid direction value is rejected by check constraint."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            direction="invalid",  # Not in choices
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)

        with pytest.raises(IntegrityError):
            await db.flush()

    async def test_invalid_mapped_by_rejected(self, db, provider_state):
        """Invalid mapped_by value is rejected by check constraint."""
        mapping = StateMapping(
            provider_state_id=provider_state.id,
            local_state="active",
            mapped_by="invalid",  # Not in choices
            mapped_at=datetime.now(UTC),
        )
        db.add(mapping)

        with pytest.raises(IntegrityError):
            await db.flush()
