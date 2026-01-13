"""State discovery service for Pattern Stack integrations.

Provides services for discovering, syncing, and managing provider states.
The StateDiscoveryService handles:
- Processing newly discovered states from providers
- Refreshing state lists and marking removed states as inactive
- Auto-mapping states using pattern matching
- Creating manual mappings

Example:
    >>> discovery = StateDiscoveryService(db)
    >>>
    >>> # Process discovered states
    >>> states = [
    ...     DiscoveredState(remote_id="1", remote_name="In Progress"),
    ...     DiscoveredState(remote_id="2", remote_name="Done"),
    ... ]
    >>> result = await discovery.discover_states("linear", "tasks", states)
    >>> print(f"Found {result.states_found}, new: {result.states_new}")
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select

from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping
from pattern_stack.atoms.integrations.states.patterns import auto_map_state_name

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


@dataclass
class DiscoveredState:
    """State discovered from a provider.

    Represents a state value received from an external provider during
    a discovery or refresh operation.

    Attributes:
        remote_id: Provider's internal ID for the state
        remote_name: Display name from provider
        remote_type: Provider's category for the state (optional)
        remote_color: Color code for UI display (optional)
        remote_position: Sort order in provider's UI (optional)
    """

    remote_id: str
    remote_name: str
    remote_type: str | None = None
    remote_color: str | None = None
    remote_position: int | None = None


@dataclass
class DiscoveryResult:
    """Result of a state discovery operation.

    Provides statistics about the discovery operation including
    how many states were found, created, updated, and auto-mapped.

    Attributes:
        provider: Provider that was queried
        entity_type: Entity type for the states
        states_found: Total number of states in the input
        states_new: Number of new states created
        states_updated: Number of existing states updated
        auto_mapped: Number of states that were auto-mapped
    """

    provider: str
    entity_type: str
    states_found: int
    states_new: int
    states_updated: int
    auto_mapped: int


class StateDiscoveryService:
    """Discovers and syncs provider states to local database.

    Handles the lifecycle of provider states including discovery,
    refresh, and automatic mapping. States are created/updated
    during discovery, and marked inactive during refresh if they
    no longer exist in the provider.

    Example:
        >>> service = StateDiscoveryService(db)
        >>>
        >>> # Discover new states
        >>> result = await service.discover_states("linear", "tasks", states)
        >>>
        >>> # Get unmapped states for manual mapping
        >>> unmapped = await service.get_unmapped_states("linear", "tasks")
        >>> for state in unmapped:
        ...     await service.create_mapping(state.id, "active")
    """

    def __init__(self, db: "AsyncSession") -> None:
        """Initialize the discovery service.

        Args:
            db: Async database session
        """
        self._db = db

    async def discover_states(
        self,
        provider: str,
        entity_type: str,
        states: list[DiscoveredState],
    ) -> DiscoveryResult:
        """Process discovered states, creating/updating ProviderState records.

        For each discovered state:
        - Creates a new ProviderState if it doesn't exist
        - Updates existing ProviderState if it already exists
        - Optionally auto-maps states using pattern matching

        Args:
            provider: Provider name (e.g., "linear", "jira")
            entity_type: Entity type for these states (e.g., "tasks")
            states: List of discovered states from the provider

        Returns:
            DiscoveryResult with statistics about the operation
        """
        now = datetime.now(UTC)
        states_new = 0
        states_updated = 0
        auto_mapped = 0

        for discovered in states:
            # Try to find existing state
            stmt = select(ProviderState).where(
                ProviderState.provider == provider,
                ProviderState.entity_type == entity_type,
                ProviderState.remote_id == discovered.remote_id,
            )
            result = await self._db.execute(stmt)
            existing = result.scalar_one_or_none()

            if existing:
                # Update existing state (mypy doesn't understand Field() nullable types)
                existing.remote_name = discovered.remote_name
                existing.remote_type = discovered.remote_type  # type: ignore[assignment]
                existing.remote_color = discovered.remote_color  # type: ignore[assignment]
                existing.remote_position = discovered.remote_position  # type: ignore[assignment]
                existing.last_seen_at = now
                existing.is_active = True
                existing.removed_at = None  # type: ignore[assignment]
                states_updated += 1
            else:
                # Create new state
                provider_state = ProviderState(
                    provider=provider,
                    entity_type=entity_type,
                    remote_id=discovered.remote_id,
                    remote_name=discovered.remote_name,
                    remote_type=discovered.remote_type,
                    remote_color=discovered.remote_color,
                    remote_position=discovered.remote_position,
                    is_active=True,
                    discovered_at=now,
                    last_seen_at=now,
                )
                self._db.add(provider_state)
                await self._db.flush()  # Get the ID for auto-mapping
                states_new += 1

                # Attempt auto-mapping
                mapping = await self.auto_map_state(provider_state)
                if mapping:
                    auto_mapped += 1

        return DiscoveryResult(
            provider=provider,
            entity_type=entity_type,
            states_found=len(states),
            states_new=states_new,
            states_updated=states_updated,
            auto_mapped=auto_mapped,
        )

    async def refresh_states(
        self,
        provider: str,
        entity_type: str,
        states: list[DiscoveredState],
    ) -> DiscoveryResult:
        """Refresh states, marking removed ones as inactive.

        Similar to discover_states but also marks states that are not
        in the provided list as inactive (removed from provider).

        Args:
            provider: Provider name (e.g., "linear", "jira")
            entity_type: Entity type for these states (e.g., "tasks")
            states: Complete list of current states from the provider

        Returns:
            DiscoveryResult with statistics about the operation
        """
        now = datetime.now(UTC)

        # First, process the discovered states
        result = await self.discover_states(provider, entity_type, states)

        # Build set of remote IDs that are still active
        active_ids = {s.remote_id for s in states}

        # Find and mark inactive states that weren't in the list
        stmt = select(ProviderState).where(
            ProviderState.provider == provider,
            ProviderState.entity_type == entity_type,
            ProviderState.is_active == True,  # noqa: E712
            ProviderState.remote_id.notin_(active_ids),
        )
        inactive_result = await self._db.execute(stmt)
        inactive_states = inactive_result.scalars().all()

        for state in inactive_states:
            state.is_active = False
            state.removed_at = now

        return result

    async def get_unmapped_states(
        self,
        provider: str,
        entity_type: str,
    ) -> list[ProviderState]:
        """Get active states that don't have any mappings.

        Useful for identifying states that need manual mapping
        configuration.

        Args:
            provider: Provider name
            entity_type: Entity type

        Returns:
            List of ProviderState records without mappings
        """
        # Get all active states for this provider/entity
        stmt = select(ProviderState).where(
            ProviderState.provider == provider,
            ProviderState.entity_type == entity_type,
            ProviderState.is_active == True,  # noqa: E712
        )
        result = await self._db.execute(stmt)
        states = result.scalars().all()

        # Filter to those without mappings
        unmapped = []
        for state in states:
            if not state.mappings:
                unmapped.append(state)

        return unmapped

    async def auto_map_state(
        self,
        provider_state: ProviderState,
    ) -> StateMapping | None:
        """Auto-map a provider state using pattern matching.

        Attempts to automatically map the provider state to a local
        state using the AUTO_MAP_PATTERNS dictionary.

        Args:
            provider_state: The provider state to map

        Returns:
            StateMapping if auto-mapping succeeded, None otherwise
        """
        local_state = auto_map_state_name(provider_state.remote_name)

        if local_state is None:
            return None

        # Create the mapping
        return await self.create_mapping(
            provider_state_id=provider_state.id,
            local_state=local_state,
            direction="both",
            is_default=False,
            mapped_by="auto",
        )

    async def create_mapping(
        self,
        provider_state_id: UUID,
        local_state: str,
        *,
        direction: str = "both",
        is_default: bool = False,
        mapped_by: str = "user",
    ) -> StateMapping:
        """Create a manual mapping for a provider state.

        Creates a new StateMapping record linking a provider state
        to a local state value.

        Args:
            provider_state_id: ID of the ProviderState to map
            local_state: Local state value (e.g., "active")
            direction: Mapping direction ("inbound", "outbound", "both")
            is_default: Whether this is the default for outbound sync
            mapped_by: Who created this mapping ("system", "user", "auto")

        Returns:
            The created StateMapping
        """
        # mypy doesn't understand SQLAlchemy relationship defaults
        mapping = StateMapping(  # type: ignore[call-arg]
            provider_state_id=provider_state_id,
            local_state=local_state,
            direction=direction,
            is_default=is_default,
            mapped_by=mapped_by,
            mapped_at=datetime.now(UTC),
        )
        self._db.add(mapping)
        await self._db.flush()

        return mapping
