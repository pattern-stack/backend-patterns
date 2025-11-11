"""Permission and visibility utilities for API responses.

This module provides declarative visibility metadata for Pydantic schema fields,
enabling permission-based filtering in API facades.

Key Components:
- FieldVisibility enum: Standard visibility levels (PUBLIC/AGENT/OWNER/ADMIN/INTERNAL)
- visible_to(): Attach visibility metadata to Pydantic fields
- Convenience helpers: public_field(), agent_field(), owner_field(), admin_field(), internal_field()

Example:
    ```python
    from pydantic import BaseModel
    from pattern_stack.atoms.api.permissions import public_field, agent_field, owner_field, internal_field

    class UserResponse(BaseModel):
        id: UUID = public_field(description="Unique identifier")
        name: str = agent_field(description="For AI context")
        email: str = owner_field(description="User email address")
        password_hash: str = internal_field(description="Hashed password")
    ```
"""

from enum import Enum
from typing import Any

from pydantic import Field


class FieldVisibility(str, Enum):
    """Field visibility levels for response filtering.

    This enum defines standard visibility levels used to control which fields
    are exposed in API responses based on user context and permissions.

    Visibility Hierarchy (for schema inheritance):
    - PUBLIC (lowest) → Basic info for any authenticated user
    - AGENT → AI agent context (between public and owner)
    - OWNER → Human resource owner's private data
    - ADMIN → Administrative access
    - INTERNAL (never exposed) → System-only fields

    Attributes:
        PUBLIC: Visible to all authenticated users
            - Use for: Basic identifying information, public metadata
            - Examples: id, name, created_at, status

        AGENT: Visible to AI agents (more than public, less than owner)
            - Use for: Business context needed for AI suggestions
            - Examples: Deal value, stage, contact info, activity timeline
            - AI agents can read but cannot modify
            - Excludes: Owner's private notes and personal strategy

        OWNER: Visible only to the resource owner
            - Use for: Private data specific to the owner
            - Examples: Private notes, personal reminders, ownership flags
            - Includes everything AGENT sees plus owner-specific fields

        ADMIN: Visible only to administrators
            - Use for: Administrative and audit information
            - Examples: Audit trails, system flags, created_by data
            - Includes everything OWNER sees plus admin fields

        INTERNAL: Never exposed via API (internal use only)
            - Use for: System-only data that should never be serialized
            - Examples: Deleted_at, internal_flags, encryption keys
            - Not visible even to admins via API

    Note:
        Inherits from str for JSON serialization compatibility.

    Example:
        ```python
        from pydantic import BaseModel
        from pattern_stack.atoms.api import agent_field, owner_field

        class AccountResponse(BaseModel):
            id: UUID = public_field()  # Everyone
            value: Decimal = agent_field()  # AI context
            private_notes: str = owner_field()  # Owner only
        ```
    """

    PUBLIC = "public"
    AGENT = "agent"
    OWNER = "owner"
    ADMIN = "admin"
    INTERNAL = "internal"


def visible_to(level: FieldVisibility, **kwargs: Any) -> Any:
    """Pydantic Field helper that attaches visibility metadata.

    Args:
        level: The visibility level for this field
        **kwargs: Additional Field parameters (default, description, etc.)

    Returns:
        Pydantic Field with visibility metadata

    Example:
        ```python
        from pydantic import BaseModel
        from pattern_stack.atoms.api import visible_to, FieldVisibility

        class UserResponse(BaseModel):
            id: UUID = visible_to(FieldVisibility.PUBLIC)
            email: str = visible_to(FieldVisibility.OWNER, description="User email")
            password_hash: str = visible_to(FieldVisibility.INTERNAL)
        ```
    """
    # Merge visibility into json_schema_extra
    existing_extra = kwargs.pop("json_schema_extra", {})
    if not isinstance(existing_extra, dict):
        existing_extra = {}

    existing_extra["visibility"] = level.value

    return Field(json_schema_extra=existing_extra, **kwargs)


def public_field(**kwargs: Any) -> Any:
    """Shorthand for public visibility field.

    Args:
        **kwargs: Additional Field parameters

    Returns:
        Pydantic Field with PUBLIC visibility

    Example:
        ```python
        class UserResponse(BaseModel):
            id: UUID = public_field(description="User identifier")
        ```
    """
    return visible_to(FieldVisibility.PUBLIC, **kwargs)


def agent_field(**kwargs: Any) -> Any:
    """Shorthand for AI agent visibility field.

    Use for fields that AI agents need for context but shouldn't
    be visible to all users:
    - Deal context (value, stage, close_date)
    - Contact info (for AI email generation)
    - Conversation history (for AI suggestions)
    - Activity timeline (for next action suggestions)

    Args:
        **kwargs: Additional Field parameters

    Returns:
        Pydantic Field with AGENT visibility

    Example:
        ```python
        class DealResponse(BaseModel):
            value: Decimal = agent_field(description="Deal value for AI context")
            stage: str = agent_field(description="Current stage")
        ```
    """
    return visible_to(FieldVisibility.AGENT, **kwargs)


def owner_field(**kwargs: Any) -> Any:
    """Shorthand for owner visibility field.

    Args:
        **kwargs: Additional Field parameters

    Returns:
        Pydantic Field with OWNER visibility

    Example:
        ```python
        class UserResponse(BaseModel):
            email: str = owner_field(description="User email address")
        ```
    """
    return visible_to(FieldVisibility.OWNER, **kwargs)


def admin_field(**kwargs: Any) -> Any:
    """Shorthand for admin visibility field.

    Args:
        **kwargs: Additional Field parameters

    Returns:
        Pydantic Field with ADMIN visibility

    Example:
        ```python
        class UserResponse(BaseModel):
            created_by: UUID = admin_field(description="Created by user ID")
        ```
    """
    return visible_to(FieldVisibility.ADMIN, **kwargs)


def internal_field(**kwargs: Any) -> Any:
    """Shorthand for internal visibility field.

    Args:
        **kwargs: Additional Field parameters

    Returns:
        Pydantic Field with INTERNAL visibility

    Example:
        ```python
        class UserResponse(BaseModel):
            password_hash: str = internal_field(description="Hashed password")
        ```
    """
    return visible_to(FieldVisibility.INTERNAL, **kwargs)
