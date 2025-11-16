"""In-memory storage backend for testing and development.

This backend stores files in memory using dictionaries. Useful for testing
and development but should not be used in production.
"""

from __future__ import annotations

import mimetypes
from datetime import UTC, datetime
from typing import Any, BinaryIO
from urllib.parse import quote

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ObjectNotFoundError,
)
from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


class MemoryStorage(StorageBase):
    """In-memory storage backend.

    Stores files in memory using nested dictionaries: {bucket: {key: (content, metadata)}}.
    """

    def __init__(self) -> None:
        """Initialize memory storage with empty storage."""
        self._storage: dict[str, dict[str, tuple[bytes, dict[str, Any]]]] = {
            "uploads": {}  # Default bucket
        }

    async def upload(
        self,
        file: bytes | BinaryIO,
        category: str,
        filename: str,
        metadata: dict[str, Any] | None = None,
    ) -> UploadResult:
        """Upload a file to memory storage."""
        # Convert file to bytes if needed
        content: bytes
        if isinstance(file, bytes):
            content = file
        else:
            # BinaryIO has a read() method that returns bytes
            content = file.read()

        # Determine bucket and key
        bucket = "uploads"
        key = f"{category}/{filename}"

        # Ensure bucket exists
        if bucket not in self._storage:
            self._storage[bucket] = {}

        # Guess content type
        content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

        # Store file with metadata
        file_metadata = metadata or {}
        self._storage[bucket][key] = (content, file_metadata)

        # Return upload result
        return UploadResult(
            bucket=bucket,
            key=key,
            url=f"memory://{bucket}/{quote(key)}",
            size=len(content),
            content_type=content_type,
            metadata=file_metadata,
        )

    async def download(self, bucket: str, key: str) -> bytes:
        """Download a file from memory storage."""
        if bucket not in self._storage:
            raise BucketNotFoundError(f"Bucket '{bucket}' not found")

        if key not in self._storage[bucket]:
            raise ObjectNotFoundError(f"Object '{key}' not found in bucket '{bucket}'")

        content, _ = self._storage[bucket][key]
        return content

    async def delete(self, bucket: str, key: str) -> bool:
        """Delete a file from memory storage."""
        if bucket not in self._storage:
            return False

        if key not in self._storage[bucket]:
            return False

        del self._storage[bucket][key]
        return True

    async def get_presigned_url(
        self, bucket: str, key: str, expires_in: int = 3600
    ) -> str:
        """Generate a presigned URL (mock for memory backend)."""
        if bucket not in self._storage:
            raise BucketNotFoundError(f"Bucket '{bucket}' not found")

        if key not in self._storage[bucket]:
            raise ObjectNotFoundError(f"Object '{key}' not found in bucket '{bucket}'")

        # Return mock presigned URL
        return f"memory://{bucket}/{quote(key)}?expires={expires_in}"

    async def list_files(self, bucket: str, prefix: str = "") -> list[FileMetadata]:
        """List files in memory storage."""
        if bucket not in self._storage:
            raise BucketNotFoundError(f"Bucket '{bucket}' not found")

        files = []
        for key, (content, metadata) in self._storage[bucket].items():
            if key.startswith(prefix):
                content_type = (
                    mimetypes.guess_type(key)[0] or "application/octet-stream"
                )
                files.append(
                    FileMetadata(
                        bucket=bucket,
                        key=key,
                        size=len(content),
                        content_type=content_type,
                        last_modified=datetime.now(UTC).isoformat(),
                        etag=f"mock-etag-{hash(key)}",
                        metadata=metadata,
                    )
                )

        return files

    async def health_check(self) -> bool:
        """Check if memory storage is healthy (always True)."""
        return True
