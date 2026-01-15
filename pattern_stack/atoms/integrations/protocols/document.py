"""Document protocol definitions for sync integration.

Defines the canonical fields and protocol for document/page entities.
Models with fields matching DocumentFields names will auto-sync those fields.

Example:
    >>> class Document(BasePattern, IntegrationMixin):
    ...     title = Field(str)       # Matches DocumentFields.title → synced
    ...     content = Field(str)     # Matches DocumentFields.content → synced
    ...     internal_tags = Field(str)  # NOT in DocumentFields → not synced
    ...
    ...     class Pattern:
    ...         sync = SyncCapability(bindings={DocumentProtocol: ["notion"]})
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from datetime import datetime


@dataclass(frozen=True)
class DocumentFields:
    """Canonical fields for document/page sync.

    These define the standard fields that can be synced between
    local document models and external providers like Notion, Confluence, etc.

    Models using SyncCapability with DocumentProtocol will auto-sync
    any fields whose names match these canonical field names.

    Attributes:
        title: Document title (required)
        content: Document body/content (markdown or rich text)
        parent_id: ID of parent document/folder (provider-specific)
        author_id: ID of document author (provider-specific)
        published_at: When the document was published/created
    """

    title: str
    content: str | None = None
    parent_id: str | None = None
    author_id: str | None = None
    published_at: datetime | None = None


@runtime_checkable
class DocumentProtocol(Protocol):
    """Protocol for document/page entities.

    Used for type checking and protocol binding in SyncCapability.
    Models don't need to explicitly implement this - they just need
    fields with matching names to auto-sync.

    Example:
        >>> class Document(BasePattern, IntegrationMixin):
        ...     title = Field(str)
        ...     content = Field(str)
        ...
        ...     class Pattern:
        ...         sync = SyncCapability(bindings={DocumentProtocol: ["notion"]})
    """

    title: str
    content: str | None
    parent_id: str | None
    author_id: str | None
    published_at: datetime | None
