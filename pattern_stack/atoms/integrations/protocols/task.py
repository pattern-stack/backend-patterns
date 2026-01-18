"""Task protocol definitions for sync integration.

Defines the canonical fields and protocol for task/issue entities.
Models with fields matching TaskFields names will auto-sync those fields.

Example:
    >>> class Task(BasePattern, IntegrationMixin):
    ...     title = Field(str)       # Matches TaskFields.title → synced
    ...     status = Field(str)      # Matches TaskFields.status → synced
    ...     internal_notes = Field(str)  # NOT in TaskFields → not synced
    ...
    ...     class Pattern:
    ...         sync = SyncCapability(bindings={TaskProtocol: ["linear"]})
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True)
class TaskFields:
    """Canonical fields for task/issue sync.

    These define the standard fields that can be synced between
    local task models and external providers like Linear, Jira, etc.

    Models using SyncCapability with TaskProtocol will auto-sync
    any fields whose names match these canonical field names.

    Attributes:
        title: Task title/summary (required)
        description: Detailed description or body text
        status: Current status/state (provider-specific string)
        priority: Priority level (0=none, 1=urgent, 2=high, 3=medium, 4=low)
        assignee_id: ID of assigned user (provider-specific)
        due_date: Due/target date for completion
    """

    title: str
    description: str | None = None
    status: str | None = None
    priority: int | None = None
    assignee_id: str | None = None
    due_date: datetime | None = None


@runtime_checkable
class TaskProtocol(Protocol):
    """Protocol for task/issue entities.

    Used for type checking and protocol binding in SyncCapability.
    Models don't need to explicitly implement this - they just need
    fields with matching names to auto-sync.

    Example:
        >>> class Task(BasePattern, IntegrationMixin):
        ...     title = Field(str)
        ...     status = Field(str)
        ...
        ...     class Pattern:
        ...         sync = SyncCapability(bindings={TaskProtocol: ["linear"]})
    """

    title: str
    description: str | None
    status: str | None
    priority: int | None
    assignee_id: str | None
    due_date: datetime | None
