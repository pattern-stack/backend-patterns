"""State resolution models for Pattern Stack integrations.

Provides domain entities for tracking provider states and their mappings
to local states. Uses BasePattern (not raw Base) as these are domain
entities requiring history and soft-delete capabilities.

ProviderState: Tracks state/status values discovered from external providers
StateMapping: Maps provider states to local state values
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, relationship

from pattern_stack.atoms.patterns import BasePattern, Field


class ProviderState(BasePattern):
    """A state/status value from an external provider.

    Tracks state values discovered from external systems like Linear, Jira,
    or Salesforce. Each state is identified by its provider, entity type,
    and remote ID (the provider's internal identifier for the state).

    The lifecycle fields (discovered_at, last_seen_at, removed_at) track
    when states are discovered, updated, and removed from the provider.
    States that are removed are marked inactive rather than deleted to
    preserve historical mapping information.

    Attributes:
        provider: Provider name (e.g., "linear", "jira")
        entity_type: Entity type this state applies to (e.g., "tasks", "contacts")
        remote_id: Provider's internal ID for this state
        remote_name: Display name from provider (e.g., "In Progress", "Done")
        remote_type: Provider's category for the state (if available)
        remote_color: Color code for UI display (if available)
        remote_position: Sort order in provider's UI (if available)
        is_active: Whether this state still exists in the provider
        discovered_at: When this state was first discovered
        last_seen_at: When this state was last seen during refresh
        removed_at: When this state was marked as removed

    Example:
        >>> state = ProviderState(
        ...     provider="linear",
        ...     entity_type="tasks",
        ...     remote_id="state_123",
        ...     remote_name="In Progress",
        ...     remote_type="started",
        ...     remote_color="#0066FF",
        ...     remote_position=2,
        ...     discovered_at=datetime.now(UTC),
        ...     last_seen_at=datetime.now(UTC),
        ... )
    """

    __tablename__ = "provider_states"

    # Identity fields
    provider = Field(
        str,
        required=True,
        index=True,
        max_length=50,
        description="Provider name (e.g., 'linear', 'jira')",
    )
    entity_type = Field(
        str,
        required=True,
        index=True,
        max_length=100,
        description="Entity type this state applies to (e.g., 'tasks')",
    )
    remote_id = Field(
        str,
        required=True,
        max_length=255,
        description="Provider's internal ID for this state",
    )

    # State info from provider
    remote_name = Field(
        str,
        required=True,
        max_length=255,
        description="Display name from provider (e.g., 'In Progress')",
    )
    remote_type = Field(
        str,
        nullable=True,
        max_length=100,
        description="Provider's category for the state",
    )
    remote_color = Field(
        str,
        nullable=True,
        max_length=50,
        description="Color code for UI display",
    )
    remote_position = Field(
        int,
        nullable=True,
        description="Sort order in provider's UI",
    )

    # Lifecycle tracking
    is_active = Field(
        bool,
        default=True,
        index=True,
        description="Whether this state still exists in the provider",
    )
    discovered_at = Field(
        datetime,
        required=True,
        description="When this state was first discovered",
    )
    last_seen_at = Field(
        datetime,
        required=True,
        description="When this state was last seen during refresh",
    )
    removed_at = Field(
        datetime,
        nullable=True,
        description="When this state was marked as removed",
    )

    # Relationship to mappings
    mappings: Mapped[list["StateMapping"]] = relationship(
        "StateMapping",
        back_populates="provider_state",
        lazy="selectin",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "provider",
            "entity_type",
            "remote_id",
            name="uq_provider_state",
        ),
    )

    def __repr__(self) -> str:
        """String representation of the provider state."""
        return (
            f"<ProviderState("
            f"provider={self.provider}, "
            f"entity_type={self.entity_type}, "
            f"remote_name={self.remote_name!r}, "
            f"is_active={self.is_active}"
            f")>"
        )


class StateMapping(BasePattern):
    """Maps a provider state to a local state value.

    Defines how provider states (e.g., Linear's "In Progress") are
    translated to local states (e.g., "active") during sync operations.
    Each mapping specifies:
    - Which provider state it maps
    - The local state value
    - The direction of the mapping (inbound, outbound, or both)
    - Whether this is the default mapping for outbound sync

    Attributes:
        provider_state_id: Reference to the ProviderState being mapped
        local_state: Local state value (e.g., "draft", "active", "done")
        local_field: Field on local model (default: "status")
        direction: Mapping direction ("inbound", "outbound", "both")
        is_default: Whether this is the default for outbound sync
        mapped_by: Who created this mapping ("system", "user", "auto")
        mapped_at: When this mapping was created

    Example:
        >>> mapping = StateMapping(
        ...     provider_state_id=state.id,
        ...     local_state="active",
        ...     direction="both",
        ...     is_default=True,
        ...     mapped_by="auto",
        ...     mapped_at=datetime.now(UTC),
        ... )
    """

    __tablename__ = "state_mappings"

    # Reference to ProviderState
    provider_state_id = Field(
        UUID,
        foreign_key="provider_states.id",
        required=True,
        index=True,
        description="Reference to the provider state being mapped",
    )

    # Mapping configuration
    local_state = Field(
        str,
        required=True,
        index=True,
        max_length=100,
        description="Local state value (e.g., 'draft', 'active', 'done')",
    )
    local_field = Field(
        str,
        default="status",
        max_length=100,
        description="Field on local model that holds the state",
    )
    direction = Field(
        str,
        default="both",
        max_length=20,
        choices=["inbound", "outbound", "both"],
        description="Mapping direction",
    )

    # Metadata
    is_default = Field(
        bool,
        default=False,
        description="Whether this is the default mapping for outbound sync",
    )
    mapped_by = Field(
        str,
        default="system",
        max_length=50,
        choices=["system", "user", "auto"],
        description="Who created this mapping",
    )
    mapped_at = Field(
        datetime,
        required=True,
        description="When this mapping was created",
    )

    # Relationship to ProviderState
    provider_state: Mapped["ProviderState"] = relationship(
        "ProviderState",
        back_populates="mappings",
        lazy="joined",
    )

    def __repr__(self) -> str:
        """String representation of the state mapping."""
        return (
            f"<StateMapping("
            f"local_state={self.local_state!r}, "
            f"direction={self.direction}, "
            f"is_default={self.is_default}"
            f")>"
        )
