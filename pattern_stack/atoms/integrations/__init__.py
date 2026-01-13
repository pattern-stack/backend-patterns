"""Integrations subsystem for Pattern Stack.

Provides infrastructure for syncing entities with external systems
(e.g., Jira, Salesforce). Core components:

- SyncRecord: Tracks entity-to-external-ID mappings
- IntegrationMixin: Marker mixin with query methods for syncable models
- SyncStatus: Enum for sync states (pending, synced, error)

Example:
    >>> from pattern_stack.atoms.integrations import IntegrationMixin, SyncStatus
    >>> from pattern_stack.atoms.patterns import ActorPattern, Field
    >>>
    >>> class Contact(ActorPattern, IntegrationMixin):
    ...     __tablename__ = "contacts"
    ...     name = Field(str, required=True)
    ...
    >>> # Create sync record
    >>> contact = Contact(name="John Doe")
    >>> sync_record = await contact.set_sync_record(db, "jira", "PROJ-123")
    >>> assert sync_record.status == SyncStatus.PENDING.value
    ...
    >>> # Mark as synced
    >>> await contact.mark_synced(db)
    >>> sync_record = await contact.get_sync_record(db)
    >>> assert sync_record.status == SyncStatus.SYNCED.value
"""

from pattern_stack.atoms.integrations.mixins import IntegrationMixin
from pattern_stack.atoms.integrations.models import SyncRecord
from pattern_stack.atoms.integrations.types import SyncStatus

__all__ = [
    "IntegrationMixin",
    "SyncRecord",
    "SyncStatus",
]
