"""Tests for StateMappingService."""

from datetime import UTC, datetime

import pytest

from pattern_stack.atoms.integrations.states.mapper import StateMappingService
from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping


@pytest.mark.asyncio
class TestStateMappingService:
    """Tests for StateMappingService."""

    async def test_resolve_inbound_by_id(self, db, provider_state, state_mapping):
        """resolve_inbound finds mapping by remote_state_id."""
        service = StateMappingService(db)

        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id=provider_state.remote_id,
        )

        assert local_state == "active"

    async def test_resolve_inbound_by_name(self, db, provider_state, state_mapping):
        """resolve_inbound finds mapping by remote_state_name."""
        service = StateMappingService(db)

        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_name="In Progress",
        )

        assert local_state == "active"

    async def test_resolve_inbound_prefers_id_over_name(self, db):
        """resolve_inbound prefers ID lookup over name lookup."""
        now = datetime.now(UTC)

        # Create two states with same name but different IDs
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_1",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_2",
            remote_name="In Progress",  # Same name
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add_all([state1, state2])
        await db.flush()

        # Map them to different local states
        mapping1 = StateMapping(
            provider_state_id=state1.id,
            local_state="active",
            mapped_at=now,
        )
        mapping2 = StateMapping(
            provider_state_id=state2.id,
            local_state="in_review",  # Different local state
            mapped_at=now,
        )
        db.add_all([mapping1, mapping2])
        await db.flush()

        service = StateMappingService(db)

        # Should use ID to find state_2's mapping
        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id="state_2",
            remote_state_name="In Progress",  # Would match state_1 or state_2
        )

        assert local_state == "in_review"

    async def test_resolve_inbound_falls_back_to_auto_map(self, db):
        """resolve_inbound uses auto-mapping when no explicit mapping exists."""
        now = datetime.now(UTC)

        # Create state without mapping
        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_unmapped",
            remote_name="In Progress",  # Known pattern
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        service = StateMappingService(db)

        # Should auto-map "In Progress" to "active"
        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id="state_unmapped",
        )

        assert local_state == "active"

    async def test_resolve_inbound_auto_map_without_provider_state(self, db):
        """resolve_inbound auto-maps by name even without ProviderState."""
        service = StateMappingService(db)

        # No ProviderState exists, but name is provided
        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_name="Done",  # Known pattern
        )

        assert local_state == "done"

    async def test_resolve_inbound_returns_none_for_unknown(self, db):
        """resolve_inbound returns None for unknown state."""
        service = StateMappingService(db)

        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_name="Completely Unknown Status",
        )

        assert local_state is None

    async def test_resolve_inbound_ignores_inactive_states(self, db):
        """resolve_inbound ignores inactive provider states."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_inactive",
            remote_name="Old Status",
            is_active=False,  # Inactive
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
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

        service = StateMappingService(db)

        # Should not find inactive state
        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id="state_inactive",
        )

        assert local_state is None

    async def test_resolve_inbound_respects_direction(self, db):
        """resolve_inbound only uses inbound or both mappings."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_outbound",
            remote_name="Custom Status",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        # Create outbound-only mapping
        mapping = StateMapping(
            provider_state_id=state.id,
            local_state="active",
            direction="outbound",  # Not inbound or both
            mapped_at=now,
        )
        db.add(mapping)
        await db.flush()

        service = StateMappingService(db)

        # Should not find outbound-only mapping
        local_state = await service.resolve_inbound(
            provider="linear",
            entity_type="tasks",
            remote_state_id="state_outbound",
        )

        # Falls back to auto-map (which returns None for "Custom Status")
        assert local_state is None

    async def test_resolve_inbound_requires_at_least_one_param(self, db):
        """resolve_inbound raises ValueError if no ID or name provided."""
        service = StateMappingService(db)

        with pytest.raises(ValueError, match="At least one of"):
            await service.resolve_inbound(
                provider="linear",
                entity_type="tasks",
            )

    async def test_resolve_outbound_basic(self, db, provider_state, state_mapping):
        """resolve_outbound finds remote state ID for local state."""
        service = StateMappingService(db)

        remote_id = await service.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="active",
        )

        assert remote_id == provider_state.remote_id

    async def test_resolve_outbound_prefers_default(self, db):
        """resolve_outbound prefers mapping marked as default."""
        now = datetime.now(UTC)

        # Create two states both mapping to "active"
        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_in_progress",
            remote_name="In Progress",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_doing",
            remote_name="Doing",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add_all([state1, state2])
        await db.flush()

        # Map both to "active", but mark state2 as default
        mapping1 = StateMapping(
            provider_state_id=state1.id,
            local_state="active",
            is_default=False,
            mapped_at=now,
        )
        mapping2 = StateMapping(
            provider_state_id=state2.id,
            local_state="active",
            is_default=True,  # Default
            mapped_at=now,
        )
        db.add_all([mapping1, mapping2])
        await db.flush()

        service = StateMappingService(db)

        remote_id = await service.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="active",
        )

        # Should return the default state
        assert remote_id == "state_doing"

    async def test_resolve_outbound_returns_none_for_unknown(self, db):
        """resolve_outbound returns None for unmapped local state."""
        service = StateMappingService(db)

        remote_id = await service.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="unknown_state",
        )

        assert remote_id is None

    async def test_resolve_outbound_ignores_inactive_states(self, db):
        """resolve_outbound ignores inactive provider states."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_inactive",
            remote_name="Inactive",
            is_active=False,  # Inactive
            discovered_at=now,
            last_seen_at=now,
            removed_at=now,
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

        service = StateMappingService(db)

        remote_id = await service.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="active",
        )

        assert remote_id is None

    async def test_resolve_outbound_respects_direction(self, db):
        """resolve_outbound only uses outbound or both mappings."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_inbound",
            remote_name="Inbound Only",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = StateMapping(
            provider_state_id=state.id,
            local_state="active",
            direction="inbound",  # Not outbound or both
            mapped_at=now,
        )
        db.add(mapping)
        await db.flush()

        service = StateMappingService(db)

        remote_id = await service.resolve_outbound(
            provider="linear",
            entity_type="tasks",
            local_state="active",
        )

        assert remote_id is None

    async def test_get_all_mappings_returns_dict(
        self, db, provider_state, state_mapping
    ):
        """get_all_mappings returns remote_id -> local_state dict."""
        service = StateMappingService(db)

        mappings = await service.get_all_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert provider_state.remote_id in mappings
        assert mappings[provider_state.remote_id] == "active"

    async def test_get_all_mappings_multiple_states(self, db):
        """get_all_mappings returns all inbound/both mappings."""
        now = datetime.now(UTC)

        states = [
            ProviderState(
                provider="linear",
                entity_type="tasks",
                remote_id=f"state_{i}",
                remote_name=name,
                is_active=True,
                discovered_at=now,
                last_seen_at=now,
            )
            for i, name in enumerate(["Backlog", "In Progress", "Done"])
        ]
        db.add_all(states)
        await db.flush()

        mappings = [
            StateMapping(
                provider_state_id=states[0].id,
                local_state="draft",
                mapped_at=now,
            ),
            StateMapping(
                provider_state_id=states[1].id,
                local_state="active",
                mapped_at=now,
            ),
            StateMapping(
                provider_state_id=states[2].id,
                local_state="done",
                mapped_at=now,
            ),
        ]
        db.add_all(mappings)
        await db.flush()

        service = StateMappingService(db)

        result = await service.get_all_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert len(result) == 3
        assert result["state_0"] == "draft"
        assert result["state_1"] == "active"
        assert result["state_2"] == "done"

    async def test_get_all_mappings_excludes_outbound_only(self, db):
        """get_all_mappings excludes outbound-only mappings."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_outbound",
            remote_name="Outbound Only",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = StateMapping(
            provider_state_id=state.id,
            local_state="active",
            direction="outbound",  # Outbound only
            mapped_at=now,
        )
        db.add(mapping)
        await db.flush()

        service = StateMappingService(db)

        result = await service.get_all_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert "state_outbound" not in result

    async def test_get_outbound_mappings_returns_dict(
        self, db, provider_state, state_mapping
    ):
        """get_outbound_mappings returns local_state -> remote_id dict."""
        service = StateMappingService(db)

        mappings = await service.get_outbound_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert "active" in mappings
        assert mappings["active"] == provider_state.remote_id

    async def test_get_outbound_mappings_prefers_default(self, db):
        """get_outbound_mappings prefers default mappings."""
        now = datetime.now(UTC)

        state1 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_not_default",
            remote_name="Not Default",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        state2 = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_default",
            remote_name="Default",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add_all([state1, state2])
        await db.flush()

        # Both map to "active"
        mapping1 = StateMapping(
            provider_state_id=state1.id,
            local_state="active",
            is_default=False,
            mapped_at=now,
        )
        mapping2 = StateMapping(
            provider_state_id=state2.id,
            local_state="active",
            is_default=True,  # Default
            mapped_at=now,
        )
        db.add_all([mapping1, mapping2])
        await db.flush()

        service = StateMappingService(db)

        result = await service.get_outbound_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert result["active"] == "state_default"

    async def test_get_outbound_mappings_excludes_inbound_only(self, db):
        """get_outbound_mappings excludes inbound-only mappings."""
        now = datetime.now(UTC)

        state = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="state_inbound",
            remote_name="Inbound Only",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add(state)
        await db.flush()

        mapping = StateMapping(
            provider_state_id=state.id,
            local_state="active",
            direction="inbound",  # Inbound only
            mapped_at=now,
        )
        db.add(mapping)
        await db.flush()

        service = StateMappingService(db)

        result = await service.get_outbound_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert "active" not in result

    async def test_filtering_by_provider_and_entity_type(self, db):
        """Services filter correctly by provider and entity_type."""
        now = datetime.now(UTC)

        # Create states for different providers/entity types
        linear_task = ProviderState(
            provider="linear",
            entity_type="tasks",
            remote_id="linear_task_state",
            remote_name="Linear Task",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        jira_issue = ProviderState(
            provider="jira",
            entity_type="issues",
            remote_id="jira_issue_state",
            remote_name="Jira Issue",
            is_active=True,
            discovered_at=now,
            last_seen_at=now,
        )
        db.add_all([linear_task, jira_issue])
        await db.flush()

        mapping1 = StateMapping(
            provider_state_id=linear_task.id,
            local_state="active",
            mapped_at=now,
        )
        mapping2 = StateMapping(
            provider_state_id=jira_issue.id,
            local_state="active",
            mapped_at=now,
        )
        db.add_all([mapping1, mapping2])
        await db.flush()

        service = StateMappingService(db)

        # Query for Linear tasks only
        linear_mappings = await service.get_all_mappings(
            provider="linear",
            entity_type="tasks",
        )

        assert "linear_task_state" in linear_mappings
        assert "jira_issue_state" not in linear_mappings

        # Query for Jira issues only
        jira_mappings = await service.get_all_mappings(
            provider="jira",
            entity_type="issues",
        )

        assert "jira_issue_state" in jira_mappings
        assert "linear_task_state" not in jira_mappings
