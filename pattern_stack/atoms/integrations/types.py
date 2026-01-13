"""Type definitions for the integrations subsystem.

Provides enums and type definitions for sync record operations.
"""

from __future__ import annotations

from enum import Enum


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
