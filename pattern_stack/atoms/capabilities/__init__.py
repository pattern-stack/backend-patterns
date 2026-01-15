"""Capabilities for Pattern Stack models.

Capabilities provide composable functionality that can be added to models
via the __capabilities__ class attribute. Each capability can:

1. Configure model behavior by setting Pattern class attributes
2. Expose API endpoints via get_router()
3. Integrate with other Pattern Stack subsystems

Available Capabilities:
- HistoryCapability: Track field changes and state transitions
- SyncCapability: Protocol-based sync with external providers (Linear, Jira, etc.)

Example:
    >>> from pattern_stack.atoms.capabilities import HistoryCapability
    >>> from pattern_stack.atoms.patterns import EventPattern
    >>>
    >>> class Order(EventPattern):
    ...     __tablename__ = "orders"
    ...     __capabilities__ = [
    ...         HistoryCapability(
    ...             track_changes=True,
    ...             track_state=True,
    ...             expose_api=True,
    ...         )
    ...     ]

Sync Example (Protocol-Based):
    >>> from pattern_stack.atoms.capabilities import SyncCapability
    >>> from pattern_stack.atoms.integrations import IntegrationMixin
    >>> from pattern_stack.atoms.integrations.protocols import TaskProtocol
    >>> from pattern_stack.atoms.patterns import ActorPattern
    >>>
    >>> class Task(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "tasks"
    ...     title = Field(str)       # Matches TaskFields.title → synced
    ...     status = Field(str)      # Matches TaskFields.status → synced
    ...     internal_notes = Field(str)  # NOT in TaskFields → not synced
    ...
    ...     class Pattern:
    ...         sync = SyncCapability(
    ...             bindings={TaskProtocol: ["linear"]},
    ...         )
"""

from pattern_stack.atoms.capabilities.history import HistoryCapability
from pattern_stack.atoms.capabilities.protocol import Capability
from pattern_stack.atoms.capabilities.sync import (
    IntegrationCapability,  # Backward compatibility alias
    SyncCapability,
)

__all__ = [
    "Capability",
    "HistoryCapability",
    "IntegrationCapability",  # Deprecated, use SyncCapability
    "SyncCapability",
]
