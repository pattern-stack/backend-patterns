"""Storage subsystem - provides object storage with swappable backends.

Public API:
- StorageBase: abstract contract for storage backends
- get_storage(): obtain the configured storage instance (singleton)
- reset_storage(): reset the singleton (primarily for tests)
- UploadResult, FileMetadata: Pydantic schemas for storage operations
- StorageError and subclasses: exception hierarchy
- storage_upload/storage_download/storage_delete/storage_get_url/storage_list: convenience async helpers
"""

from __future__ import annotations

from typing import Any, BinaryIO

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ConnectionError,
    DownloadError,
    ObjectNotFoundError,
    StorageError,
    UploadError,
)
from pattern_stack.atoms.storage.factory import get_storage, reset_storage
from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


async def storage_upload(
    file: bytes | BinaryIO,
    category: str,
    filename: str,
    metadata: dict[str, Any] | None = None,
) -> UploadResult:
    """Convenience function to upload a file to storage.

    Args:
        file: File content as bytes or file-like object
        category: Storage category (e.g., "attachments", "templates")
        filename: Name for the stored file
        metadata: Optional metadata dictionary

    Returns:
        UploadResult with bucket, key, URL, size, and content type

    Raises:
        StorageError: If upload fails
        BucketNotFoundError: If target bucket doesn't exist
    """
    storage = get_storage()
    return await storage.upload(
        file=file, category=category, filename=filename, metadata=metadata
    )


async def storage_download(bucket: str, key: str) -> bytes:
    """Convenience function to download a file from storage.

    Args:
        bucket: Bucket name
        key: Object key

    Returns:
        File content as bytes

    Raises:
        ObjectNotFoundError: If object doesn't exist
        DownloadError: If download fails
    """
    storage = get_storage()
    return await storage.download(bucket, key)


async def storage_delete(bucket: str, key: str) -> bool:
    """Convenience function to delete a file from storage.

    Args:
        bucket: Bucket name
        key: Object key

    Returns:
        True if object was deleted, False if it didn't exist

    Raises:
        StorageError: If deletion fails
    """
    storage = get_storage()
    return await storage.delete(bucket, key)


async def storage_get_url(bucket: str, key: str, expires_in: int = 3600) -> str:
    """Convenience function to generate a presigned URL.

    Args:
        bucket: Bucket name
        key: Object key
        expires_in: URL expiration time in seconds (default: 1 hour)

    Returns:
        Presigned URL string

    Raises:
        ObjectNotFoundError: If object doesn't exist
        StorageError: If URL generation fails
    """
    storage = get_storage()
    return await storage.get_presigned_url(bucket, key, expires_in)


async def storage_list(bucket: str, prefix: str | None = None) -> list[FileMetadata]:
    """Convenience function to list files in storage.

    Args:
        bucket: Bucket name
        prefix: Optional key prefix to filter results

    Returns:
        List of FileMetadata objects

    Raises:
        BucketNotFoundError: If bucket doesn't exist
        StorageError: If listing fails
    """
    storage = get_storage()
    return await storage.list_files(bucket, prefix or "")


__all__ = [
    "BucketNotFoundError",
    "ConnectionError",
    "DownloadError",
    "FileMetadata",
    "ObjectNotFoundError",
    "StorageBase",
    "StorageError",
    "UploadError",
    "UploadResult",
    "get_storage",
    "reset_storage",
    "storage_delete",
    "storage_download",
    "storage_get_url",
    "storage_list",
    "storage_upload",
]
