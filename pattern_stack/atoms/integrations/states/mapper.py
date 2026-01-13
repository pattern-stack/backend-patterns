"""State mapping service for Pattern Stack integrations.

Provides the StateMappingService for resolving state mappings during
sync operations. Handles both inbound (provider -> local) and outbound
(local -> provider) state resolution.

Example:
    >>> mapper = StateMappingService(db)
    >>>
    >>> # Resolve inbound: provider state to local state
    >>> local_state = await mapper.resolve_inbound(
    ...     provider="linear",
    ...     entity_type="tasks",
    ...     remote_state_name="In Progress",
    ... )
    >>> assert local_state == "active"
    >>>
    >>> # Resolve outbound: local state to provider state ID
    >>> remote_id = await mapper.resolve_outbound(
    ...     provider="linear",
    ...     entity_type="tasks",
    ...     local_state="active",
    ... )
"""

from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from pattern_stack.atoms.integrations.states.models import ProviderState, StateMapping
from pattern_stack.atoms.integrations.states.patterns import auto_map_state_name

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class StateMappingService:
    """Resolves state mappings during sync operations.

    Handles the bidirectional mapping between provider states and
    local states:
    - Inbound: Maps provider state IDs/names to local state values
    - Outbound: Maps local state values to provider state IDs

    For inbound resolution, the service first checks for explicit
    mappings, then falls back to auto-mapping using pattern matching.

    For outbound resolution, the service uses the is_default flag
    to determine which provider state to use when multiple mappings
    exist for the same local state.

    Example:
        >>> mapper = StateMappingService(db)
        >>>
        >>> # Inbound: what local state matches "In Progress"?
        >>> local = await mapper.resolve_inbound(
        ...     "linear", "tasks", remote_state_name="In Progress"
        ... )
        >>>
        >>> # Outbound: what remote state ID for "active"?
        >>> remote_id = await mapper.resolve_outbound("linear", "tasks", "active")
    """

    def __init__(self, db: "AsyncSession") -> None:
        """Initialize the mapping service.

        Args:
            db: Async database session
        """
        self._db = db

    async def resolve_inbound(
        self,
        provider: str,
        entity_type: str,
        remote_state_id: str | None = None,
        remote_state_name: str | None = None,
    ) -> str | None:
        """Resolve a remote state to a local state value.

        Attempts resolution in the following order:
        1. If remote_state_id provided, look up by ID and check mappings
        2. If remote_state_name provided, look up by name and check mappings
        3. Fall back to auto-mapping using pattern matching on name

        At least one of remote_state_id or remote_state_name must be provided.

        Args:
            provider: Provider name (e.g., "linear", "jira")
            entity_type: Entity type (e.g., "tasks")
            remote_state_id: Provider's ID for the state (optional)
            remote_state_name: Provider's name for the state (optional)

        Returns:
            Local state value (e.g., "active") or None if no mapping found

        Raises:
            ValueError: If neither remote_state_id nor remote_state_name provided
        """
        if remote_state_id is None and remote_state_name is None:
            raise ValueError(
                "At least one of remote_state_id or remote_state_name must be provided"
            )

        provider_state: ProviderState | None = None

        # Try to find by ID first
        if remote_state_id is not None:
            stmt = (
                select(ProviderState)
                .options(selectinload(ProviderState.mappings))
                .where(
                    ProviderState.provider == provider,
                    ProviderState.entity_type == entity_type,
                    ProviderState.remote_id == remote_state_id,
                    ProviderState.is_active == True,  # noqa: E712
                )
            )
            result = await self._db.execute(stmt)
            provider_state = result.scalar_one_or_none()

        # If not found by ID, try by name
        if provider_state is None and remote_state_name is not None:
            stmt = (
                select(ProviderState)
                .options(selectinload(ProviderState.mappings))
                .where(
                    ProviderState.provider == provider,
                    ProviderState.entity_type == entity_type,
                    ProviderState.remote_name == remote_state_name,
                    ProviderState.is_active == True,  # noqa: E712
                )
            )
            result = await self._db.execute(stmt)
            provider_state = result.scalar_one_or_none()

        # If we found a provider state, check for mappings
        if provider_state is not None:
            # Look for inbound or bidirectional mapping
            for mapping in provider_state.mappings:
                if mapping.direction in ("inbound", "both"):
                    return mapping.local_state

        # Fall back to auto-mapping if we have a name
        name_to_map = (
            provider_state.remote_name if provider_state else remote_state_name
        )
        if name_to_map:
            return auto_map_state_name(name_to_map)

        return None

    async def resolve_outbound(
        self,
        provider: str,
        entity_type: str,
        local_state: str,
    ) -> str | None:
        """Resolve a local state to a remote state ID.

        Finds the provider state ID to use for a given local state.
        When multiple mappings exist, the one marked as is_default=True
        is preferred.

        Args:
            provider: Provider name (e.g., "linear", "jira")
            entity_type: Entity type (e.g., "tasks")
            local_state: Local state value (e.g., "active")

        Returns:
            Remote state ID or None if no mapping found
        """
        # Find mappings for this local state
        stmt = (
            select(StateMapping)
            .join(ProviderState)
            .where(
                ProviderState.provider == provider,
                ProviderState.entity_type == entity_type,
                ProviderState.is_active == True,  # noqa: E712
                StateMapping.local_state == local_state,
                StateMapping.direction.in_(["outbound", "both"]),
            )
            .options(selectinload(StateMapping.provider_state))
        )
        result = await self._db.execute(stmt)
        mappings = list(result.scalars().all())

        if not mappings:
            return None

        # Prefer default mapping
        for mapping in mappings:
            if mapping.is_default:
                return mapping.provider_state.remote_id

        # Otherwise return first mapping
        return mappings[0].provider_state.remote_id

    async def get_all_mappings(
        self,
        provider: str,
        entity_type: str,
    ) -> dict[str, str]:
        """Get all inbound mappings as a dictionary.

        Returns a mapping from remote state IDs to local state values
        for all active provider states with inbound/bidirectional mappings.

        Args:
            provider: Provider name
            entity_type: Entity type

        Returns:
            Dict mapping remote_id -> local_state
        """
        stmt = (
            select(ProviderState)
            .options(selectinload(ProviderState.mappings))
            .where(
                ProviderState.provider == provider,
                ProviderState.entity_type == entity_type,
                ProviderState.is_active == True,  # noqa: E712
            )
        )
        result = await self._db.execute(stmt)
        states = result.scalars().all()

        mappings: dict[str, str] = {}
        for state in states:
            for mapping in state.mappings:
                if mapping.direction in ("inbound", "both"):
                    mappings[state.remote_id] = mapping.local_state
                    break  # Only use first mapping per state

        return mappings

    async def get_outbound_mappings(
        self,
        provider: str,
        entity_type: str,
    ) -> dict[str, str]:
        """Get all outbound mappings as a dictionary.

        Returns a mapping from local state values to remote state IDs
        for all active provider states with outbound/bidirectional mappings.
        When multiple mappings exist for the same local state, the default
        is preferred.

        Args:
            provider: Provider name
            entity_type: Entity type

        Returns:
            Dict mapping local_state -> remote_id
        """
        stmt = (
            select(StateMapping)
            .join(ProviderState)
            .where(
                ProviderState.provider == provider,
                ProviderState.entity_type == entity_type,
                ProviderState.is_active == True,  # noqa: E712
                StateMapping.direction.in_(["outbound", "both"]),
            )
            .options(selectinload(StateMapping.provider_state))
            .order_by(StateMapping.is_default.desc())  # Defaults first
        )
        result = await self._db.execute(stmt)
        all_mappings = result.scalars().all()

        # Build dict, only keeping first (default-preferred) for each local_state
        mappings: dict[str, str] = {}
        for mapping in all_mappings:
            if mapping.local_state not in mappings:
                mappings[mapping.local_state] = mapping.provider_state.remote_id

        return mappings
