"""Fixtures for state resolution subsystem tests."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from pattern_stack.atoms.integrations.states.discovery import DiscoveredState
from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping

# Note: db fixture is inherited from parent conftest.py
# (pattern_stack/__tests__/atoms/integrations/conftest.py)


@pytest.fixture
def provider_state_data() -> dict:
    """Base data for creating a ProviderState."""
    now = datetime.now(UTC)
    return {
        "provider": "linear",
        "entity_type": "tasks",
        "remote_id": f"state_{uuid4().hex[:8]}",
        "remote_name": "In Progress",
        "remote_type": "started",
        "remote_color": "#0066FF",
        "remote_position": 2,
        "is_active": True,
        "discovered_at": now,
        "last_seen_at": now,
    }


@pytest.fixture
async def provider_state(db, provider_state_data) -> ProviderState:
    """Create and persist a ProviderState."""
    state = ProviderState(**provider_state_data)
    db.add(state)
    await db.flush()
    return state


@pytest.fixture
async def provider_state_done(db) -> ProviderState:
    """Create a 'Done' provider state."""
    now = datetime.now(UTC)
    state = ProviderState(
        provider="linear",
        entity_type="tasks",
        remote_id=f"state_done_{uuid4().hex[:8]}",
        remote_name="Done",
        remote_type="completed",
        remote_color="#00AA00",
        remote_position=5,
        is_active=True,
        discovered_at=now,
        last_seen_at=now,
    )
    db.add(state)
    await db.flush()
    return state


@pytest.fixture
async def state_mapping(db, provider_state) -> StateMapping:
    """Create and persist a StateMapping."""
    mapping = StateMapping(
        provider_state_id=provider_state.id,
        local_state="active",
        direction="both",
        is_default=True,
        mapped_by="user",
        mapped_at=datetime.now(UTC),
    )
    db.add(mapping)
    await db.flush()
    return mapping


@pytest.fixture
def discovered_states() -> list[DiscoveredState]:
    """Sample discovered states for testing."""
    return [
        DiscoveredState(
            remote_id="state_backlog",
            remote_name="Backlog",
            remote_type="unstarted",
            remote_color="#999999",
            remote_position=1,
        ),
        DiscoveredState(
            remote_id="state_in_progress",
            remote_name="In Progress",
            remote_type="started",
            remote_color="#0066FF",
            remote_position=2,
        ),
        DiscoveredState(
            remote_id="state_in_review",
            remote_name="In Review",
            remote_type="started",
            remote_color="#FFAA00",
            remote_position=3,
        ),
        DiscoveredState(
            remote_id="state_done",
            remote_name="Done",
            remote_type="completed",
            remote_color="#00AA00",
            remote_position=4,
        ),
    ]


@pytest.fixture
def jira_provider_state_data() -> dict:
    """Data for a Jira provider state."""
    now = datetime.now(UTC)
    return {
        "provider": "jira",
        "entity_type": "issues",
        "remote_id": "10001",
        "remote_name": "To Do",
        "remote_type": "TODO",
        "is_active": True,
        "discovered_at": now,
        "last_seen_at": now,
    }
