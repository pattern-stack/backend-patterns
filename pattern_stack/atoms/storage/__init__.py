"""Storage subsystem - provides object storage with swappable backends.

Public API:
- get_storage(): Factory function to obtain configured storage instance
- reset_storage(): Reset singleton storage instance (primarily for testing)
- resolve_bucket(): Map storage categories to bucket names
- generate_key(): Generate S3 keys with optional UUID and filename sanitization
- BucketRouter: Utility class for bucket and key operations
- StorageBase: Abstract contract for storage backends
"""

from pattern_stack.atoms.storage.factory import get_storage, reset_storage
from pattern_stack.atoms.storage.routing import (
    BucketRouter,
    generate_key,
    resolve_bucket,
)

__all__ = [
    "get_storage",
    "reset_storage",
    "resolve_bucket",
    "generate_key",
    "BucketRouter",
]
