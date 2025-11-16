"""Storage subsystem - provides object storage with swappable backends.

This is the foundation of the storage subsystem. Backend implementations
and factory functions will be added in future tasks.

Public API:
- StorageBase: abstract contract for storage backends
- UploadResult: schema for upload operation results
- FileMetadata: schema for file metadata
- BucketConfig: schema for bucket configuration
- StorageSettings: configuration class
- get_storage_settings: get cached settings instance
"""

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.config import StorageSettings, get_storage_settings
from pattern_stack.atoms.storage.schemas import (
    BucketConfig,
    FileMetadata,
    UploadResult,
)

__all__ = [
    "BucketConfig",
    "FileMetadata",
    "StorageBase",
    "StorageSettings",
    "UploadResult",
    "get_storage_settings",
]
