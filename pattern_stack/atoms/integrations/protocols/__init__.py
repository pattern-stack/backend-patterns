"""Protocol definitions for sync integration.

This module provides canonical field definitions and protocols for
different entity types. Models using SyncCapability will auto-sync
fields whose names match protocol canonical fields.

Key concepts:
- **Protocol**: Defines capability contract (TaskProtocol, DocumentProtocol)
- **Fields**: Frozen dataclass of canonical field names (TaskFields, DocumentFields)
- **Convention**: If model field name matches protocol field → synced

Example:
    >>> from pattern_stack.atoms.integrations.protocols import (
    ...     TaskProtocol,
    ...     TaskFields,
    ...     get_protocol_field_names,
    ...     get_synced_fields,
    ... )
    >>>
    >>> # Get canonical field names for a protocol
    >>> fields = get_protocol_field_names(TaskProtocol)
    >>> assert "title" in fields
    >>> assert "status" in fields
    >>>
    >>> # Get synced fields for a model + protocol
    >>> synced = get_synced_fields(MyTaskModel, TaskProtocol)
"""

from __future__ import annotations

import dataclasses
from typing import Any

from pattern_stack.atoms.integrations.protocols.document import (
    DocumentFields,
    DocumentProtocol,
)
from pattern_stack.atoms.integrations.protocols.task import (
    TaskFields,
    TaskProtocol,
)

__all__ = [
    "PROTOCOL_FIELDS",
    "DocumentFields",
    "DocumentProtocol",
    "TaskFields",
    "TaskProtocol",
    "get_protocol_field_names",
    "get_synced_fields",
    "register_protocol",
]


# Registry mapping protocol types to their field dataclasses
PROTOCOL_FIELDS: dict[type, type] = {
    TaskProtocol: TaskFields,
    DocumentProtocol: DocumentFields,
}


def register_protocol(protocol: type, fields_class: type) -> None:
    """Register a protocol with its canonical fields dataclass.

    This allows extending the protocol system with custom protocols.

    Args:
        protocol: The Protocol class (e.g., TaskProtocol)
        fields_class: Frozen dataclass defining canonical fields

    Example:
        >>> @dataclass(frozen=True)
        ... class ContactFields:
        ...     name: str
        ...     email: str | None = None
        ...
        >>> class ContactProtocol(Protocol):
        ...     name: str
        ...     email: str | None
        ...
        >>> register_protocol(ContactProtocol, ContactFields)
    """
    PROTOCOL_FIELDS[protocol] = fields_class


def get_protocol_field_names(protocol: type) -> set[str]:
    """Get canonical field names for a protocol.

    Returns the set of field names defined in the protocol's
    corresponding Fields dataclass.

    Args:
        protocol: The Protocol class to get fields for

    Returns:
        Set of field names, or empty set if protocol not registered

    Example:
        >>> fields = get_protocol_field_names(TaskProtocol)
        >>> assert "title" in fields
        >>> assert "status" in fields
        >>> assert "description" in fields
    """
    fields_class = PROTOCOL_FIELDS.get(protocol)
    if not fields_class:
        return set()
    return {f.name for f in dataclasses.fields(fields_class)}


def get_model_field_names(model: type) -> set[str]:
    """Get field names from a model class.

    Extracts field names from SQLAlchemy models or dataclasses.

    Args:
        model: The model class to inspect

    Returns:
        Set of field names defined on the model
    """
    # Try SQLAlchemy mapper first
    if hasattr(model, "__mapper__"):
        return set(model.__mapper__.columns.keys())

    # Try __table__ for declarative models
    if hasattr(model, "__table__"):
        return set(model.__table__.columns.keys())

    # Try dataclass fields
    if dataclasses.is_dataclass(model):
        return {f.name for f in dataclasses.fields(model)}

    # Fall back to __annotations__
    annotations: dict[str, Any] = getattr(model, "__annotations__", {})
    return set(annotations.keys())


def get_synced_fields(model: type, protocol: type) -> list[str]:
    """Get model fields that match protocol's canonical fields.

    Returns the intersection of model field names and protocol
    canonical field names. These are the fields that will be
    automatically synced.

    Args:
        model: The model class to inspect
        protocol: The Protocol class to match against

    Returns:
        Sorted list of field names that exist in both model and protocol

    Example:
        >>> class Task(BasePattern):
        ...     title = Field(str)
        ...     status = Field(str)
        ...     internal_notes = Field(str)  # Not in TaskFields
        ...
        >>> synced = get_synced_fields(Task, TaskProtocol)
        >>> assert "title" in synced
        >>> assert "status" in synced
        >>> assert "internal_notes" not in synced
    """
    protocol_fields = get_protocol_field_names(protocol)
    model_fields = get_model_field_names(model)
    return sorted(model_fields & protocol_fields)
