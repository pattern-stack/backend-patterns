"""Type definitions for the integrations subsystem.

Provides enums and type definitions for sync record operations.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from uuid import UUID


class SyncStatus(str, Enum):
    """Status of an entity's sync state with an external provider.

    Represents the current synchronization state between a local entity
    and its external representation.

    States:
    - PENDING: Entity has been linked but not yet synced
    - SYNCED: Entity is synchronized with external system
    - ERROR: Last sync attempt failed
    """

    PENDING = "pending"
    SYNCED = "synced"
    ERROR = "error"


class ConnectionStatus(str, Enum):
    """Lifecycle status of a connection to an external provider.

    States:
    - PENDING: Connection created but awaiting setup/authorization
    - ACTIVE: Connection is working and can process webhooks/syncs
    - INACTIVE: Connection paused by admin (won't process events)
    - ERROR: Connection has encountered an error (check last_error)
    """

    PENDING = "pending"
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class WebhookEventStatus(str, Enum):
    """Processing status of a received webhook event.

    States:
    - RECEIVED: Webhook received but not yet queued
    - QUEUED: Job has been queued for processing
    - PROCESSING: Handler is actively processing the event
    - COMPLETED: Event processed successfully
    - FAILED: Processing failed (check error_message)
    """

    RECEIVED = "received"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SyncMode(str, Enum):
    """Direction of synchronization for an entity.

    Defines how data flows between local and external systems:
    - INBOUND: Provider → Local only (read-only from provider)
    - OUTBOUND: Local → Provider only (push changes to provider)
    - BIDIRECTIONAL: Both directions (full two-way sync)
    - MANUAL: No automatic sync (triggered explicitly)

    Example:
        >>> from pattern_stack.atoms.integrations.types import SyncMode
        >>>
        >>> # For entities created externally and imported
        >>> sync_mode = SyncMode.INBOUND
        >>>
        >>> # For entities we push to external systems
        >>> sync_mode = SyncMode.OUTBOUND
    """

    INBOUND = "inbound"
    OUTBOUND = "outbound"
    BIDIRECTIONAL = "bidirectional"
    MANUAL = "manual"


@dataclass(frozen=True)
class SyncContext:
    """Context for sync operations to prevent infinite loops.

    When an inbound webhook updates a local entity, we must NOT
    trigger an outbound sync back to the same provider. SyncContext
    tracks the originating source to enable this filtering.

    Attributes:
        source_provider: Which provider triggered this sync (None if local)
        correlation_id: UUID for tracing related operations
        triggered_by: What initiated the sync ("webhook", "manual", "schedule", "system")

    Example:
        >>> from pattern_stack.atoms.integrations.types import SyncContext
        >>> from uuid import uuid4
        >>>
        >>> # Inbound webhook handler sets context
        >>> context = SyncContext(
        ...     source_provider="linear",
        ...     correlation_id=uuid4(),
        ...     triggered_by="webhook",
        ... )
        >>>
        >>> # Event handler checks context before queueing outbound
        >>> if context.source_provider != target_provider:
        ...     queue.enqueue("integration.sync_outbound", ...)
    """

    source_provider: str | None = None
    correlation_id: UUID | None = None
    triggered_by: str = "system"
