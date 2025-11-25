"""Storage subsystem - provides object storage with swappable backends.

Public API:
- StorageBase: abstract contract for storage backends
- get_storage(): obtain configured storage instance
- reset_storage(): reset singleton (for testing)
- S3Storage: S3/MinIO backend implementation
- Exceptions: BucketNotFoundError, ObjectNotFoundError, StorageError, etc.
- Sync utilities: upload_with_transaction, delete_with_cleanup
"""

from __future__ import annotations

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ObjectNotFoundError,
    StorageConfigurationError,
    StorageConnectionError,
    StorageError,
)
from pattern_stack.atoms.storage.factory import get_storage, reset_storage
from pattern_stack.atoms.storage.sync import (
    RollbackError,
    SyncError,
    delete_with_cleanup,
    upload_with_transaction,
)

__all__ = [
    "BucketNotFoundError",
    "ObjectNotFoundError",
    "RollbackError",
    "S3Storage",
    "StorageBase",
    "StorageConfigurationError",
    "StorageConnectionError",
    "StorageError",
    "SyncError",
    "delete_with_cleanup",
    "get_storage",
    "reset_storage",
    "upload_with_transaction",
]
