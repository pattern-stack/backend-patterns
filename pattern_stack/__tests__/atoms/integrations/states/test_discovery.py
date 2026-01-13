"""Tests for StateDiscoveryService."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from pattern_stack.atoms.integrations.states.discovery import (
    DiscoveredState,
    DiscoveryResult,
    StateDiscoveryService,
)
from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping


@pytest.mark.asyncio
class TestStateDiscoveryService:
    """Tests for StateDiscoveryService."""

    async def test_discover_states_creates_new(self, db, discovered_states):
        """Discovering states creates new ProviderState records."""
        service = StateDiscoveryService(db)

        result = await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=discovered_states,
        )

        assert result.states_found == 4
        assert result.states_new == 4
        assert result.states_updated == 0
        assert result.provider == "linear"
        assert result.entity_type == "tasks"

        # Verify states were created
        stmt = select(ProviderState).where(
            ProviderState.provider == "linear",
            ProviderState.entity_type == "tasks",
        )
        db_result = await db.execute(stmt)
        states = db_result.scalars().all()
        assert len(states) == 4

    async def test_discover_states_updates_existing(self, db, discovered_states):
        """Re-discovering states updates existing records."""
        service = StateDiscoveryService(db)

        # First discovery
        await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=discovered_states,
        )

        # Modify a state's name
        modified_states = [
            DiscoveredState(
                remote_id="state_backlog",
                remote_name="Backlog (Updated)",  # Changed name
                remote_type="unstarted",
            ),
        ]

        # Second discovery
        result = await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=modified_states,
        )

        assert result.states_found == 1
        assert result.states_new == 0
        assert result.states_updated == 1

        # Verify state was updated
        stmt = select(ProviderState).where(
            ProviderState.provider == "linear",
            ProviderState.remote_id == "state_backlog",
        )
        db_result = await db.execute(stmt)
        state = db_result.scalar_one()
        assert state.remote_name == "Backlog (Updated)"

    async def test_discover_states_auto_maps_known_patterns(self, db):
        """Auto-maps states with known pattern names."""
        service = StateDiscoveryService(db)

        states = [
            DiscoveredState(remote_id="s1", remote_name="Backlog"),
            DiscoveredState(remote_id="s2", remote_name="In Progress"),
            DiscoveredState(remote_id="s3", remote_name="Done"),
            DiscoveredState(remote_id="s4", remote_name="Custom Status"),
        ]

        result = await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=states,
        )

        # Should auto-map 3 of 4 (backlog->draft, in progress->active, done->done)
        assert result.auto_mapped == 3

        # Verify mappings were created
        stmt = select(StateMapping)
        db_result = await db.execute(stmt)
        mappings = db_result.scalars().all()
        assert len(mappings) == 3

        local_states = {m.local_state for m in mappings}
        assert local_states == {"draft", "active", "done"}

    async def test_discover_states_preserves_optional_fields(self, db):
        """Discovery preserves all optional fields."""
        service = StateDiscoveryService(db)

        states = [
            DiscoveredState(
                remote_id="s1",
                remote_name="In Progress",
                remote_type="started",
                remote_color="#0066FF",
                remote_position=2,
            ),
        ]

        await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=states,
        )

        stmt = select(ProviderState).where(
            ProviderState.remote_id == "s1",
        )
        db_result = await db.execute(stmt)
        state = db_result.scalar_one()

        assert state.remote_type == "started"
        assert state.remote_color == "#0066FF"
        assert state.remote_position == 2

    async def test_refresh_states_marks_missing_inactive(self, db):
        """Refresh marks states not in list as inactive."""
        service = StateDiscoveryService(db)

        # Initial discovery with 4 states
        initial_states = [
            DiscoveredState(remote_id="s1", remote_name="Backlog"),
            DiscoveredState(remote_id="s2", remote_name="In Progress"),
            DiscoveredState(remote_id="s3", remote_name="Done"),
            DiscoveredState(remote_id="s4", remote_name="Cancelled"),
        ]
        await service.discover_states(
            provider="linear",
            entity_type="tasks",
            states=initial_states,
        )

        # Refresh with only 2 states (s3, s4 removed)
        current_states = [
            DiscoveredState(remote_id="s1", remote_name="Backlog"),
            DiscoveredState(remote_id="s2", remote_name="In Progress"),
        ]
        await service.refresh_states(
            provider="linear",
            entity_type="tasks",
            states=current_states,
        )

        # Check states
        stmt = select(ProviderState).where(
            ProviderState.provider == "linear",
        )
        db_result = await db.execute(stmt)
        all_states = db_result.scalars().all()

        active_states = [s for s in all_states if s.is_active]
        inactive_states = [s for s in all_states if not s.is_active]

        assert len(active_states) == 2
        assert len(inactive_states) == 2

        # Inactive states should have removed_at set
        for state in inactive_states:
            assert state.removed_at is not None

    async def test_refresh_states_reactivates_returned_states(self, db):
        """Refresh reactivates states that return."""
        service = StateDiscoveryService(db)

        # Initial state
        now = datetime.now(UTC)
        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="s1",
            remote_name="Old Name",
            is_active=False,
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
        )
        db.add(state)
        await db.flush()

        # Refresh with the state present again
        current_states = [
            DiscoveredState(remote_id="s1", remote_name="New Name"),
        ]
        await service.refresh_states(
            provider="linear",
            entity_type="tasks",
            states=current_states,
        )

        # State should be active again
        stmt = select(ProviderState).where(ProviderState.remote_id == "s1")
        db_result = await db.execute(stmt)
        refreshed = db_result.scalar_one()

        assert refreshed.is_active is True
        assert refreshed.removed_at is None
        assert refreshed.remote_name == "New Name"

    async def test_get_unmapped_states_returns_states_without_mappings(self, db):
        """get_unmapped_states returns states without mappings."""
        service = StateDiscoveryService(db)
        now = datetime.now(UTC)

        # Create states directly (bypassing auto-mapping)
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_with_mapping",
            remote_name="With Mapping",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_without_mapping",
            remote_name="Without Mapping",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add_all([state1, state2])
        await db.flush()

        # Add mapping only for first state
        await service.create_mapping(
            provider_state_id=state1.id,
            local_state="active",
        )

        # Get unmapped
        unmapped = await service.get_unmapped_states("linear", "tasks")

        assert len(unmapped) == 1
        assert unmapped[0].remote_id == "state_without_mapping"

    async def test_get_unmapped_states_excludes_inactive(self, db):
        """get_unmapped_states excludes inactive states."""
        service = StateDiscoveryService(db)
        now = datetime.now(UTC)

        # Create active state without mapping
        active = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="active_state",
            remote_name="Active",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        # Create inactive state without mapping
        inactive = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="inactive_state",
            remote_name="Inactive",
            is_active=False,
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
        )
        db.add_all([active, inactive])
        await db.flush()

        unmapped = await service.get_unmapped_states("linear", "tasks")

        assert len(unmapped) == 1
        assert unmapped[0].remote_id == "active_state"

    async def test_auto_map_state_creates_mapping(self, db):
        """auto_map_state creates mapping for known pattern."""
        service = StateDiscoveryService(db)
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="s1",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = await service.auto_map_state(state)

        assert mapping is not None
        assert mapping.local_state == "active"
        assert mapping.mapped_by == "auto"
        assert mapping.direction == "both"

    async def test_auto_map_state_returns_none_for_unknown(self, db):
        """auto_map_state returns None for unknown pattern."""
        service = StateDiscoveryService(db)
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="s1",
            remote_name="Custom Unique Status",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = await service.auto_map_state(state)

        assert mapping is None

    async def test_create_mapping_basic(self, db, provider_state):
        """create_mapping creates a mapping."""
        service = StateDiscoveryService(db)

        mapping = await service.create_mapping(
            provider_state_id=provider_state.id,
            local_state="active",
        )

        assert mapping.id is not None
        assert mapping.local_state == "active"
        assert mapping.direction == "both"
        assert mapping.mapped_by == "user"

    async def test_create_mapping_with_options(self, db, provider_state):
        """create_mapping respects all options."""
        service = StateDiscoveryService(db)

        mapping = await service.create_mapping(
            provider_state_id=provider_state.id,
            local_state="active",
            direction="inbound",
            is_default=True,
            mapped_by="system",
        )

        assert mapping.direction == "inbound"
        assert mapping.is_default is True
        assert mapping.mapped_by == "system"


@pytest.mark.asyncio
class TestDiscoveryResult:
    """Tests for DiscoveryResult dataclass."""

    def test_discovery_result_fields(self):
        """DiscoveryResult has all expected fields."""
        result = DiscoveryResult(
            provider="linear",
            entity_type="tasks",
            states_found=10,
            states_new=5,
            states_updated=3,
            auto_mapped=4,
        )

        assert result.provider == "linear"
        assert result.entity_type == "tasks"
        assert result.states_found == 10
        assert result.states_new == 5
        assert result.states_updated == 3
        assert result.auto_mapped == 4


@pytest.mark.asyncio
class TestDiscoveredState:
    """Tests for DiscoveredState dataclass."""

    def test_discovered_state_required_fields(self):
        """DiscoveredState requires id and name."""
        state = DiscoveredState(
            remote_id="123",
            remote_name="In Progress",
        )

        assert state.remote_id == "123"
        assert state.remote_name == "In Progress"
        assert state.remote_type is None
        assert state.remote_color is None
        assert state.remote_position is None

    def test_discovered_state_all_fields(self):
        """DiscoveredState accepts all optional fields."""
        state = DiscoveredState(
            remote_id="123",
            remote_name="In Progress",
            remote_type="started",
            remote_color="#0066FF",
            remote_position=2,
        )

        assert state.remote_type == "started"
        assert state.remote_color == "#0066FF"
        assert state.remote_position == 2
