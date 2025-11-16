"""Abstract base contract for storage backends.

Defines the minimal async API that all storage backends must implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


class StorageBase(ABC):
    """Abstract base class for storage backend implementations.

    All storage backends must implement these methods to provide
    object storage functionality.
    """

    @abstractmethod
    async def upload(
        self,
        file: bytes,
        category: str,
        filename: str,
        metadata: dict[str, Any] | None = None,
    ) -> UploadResult:
        """Upload a file to storage.

        Args:
            file: File content as bytes
            category: Logical category (maps to bucket via config)
            filename: Desired filename (will be used as key)
            metadata: Optional metadata to attach to the file

        Returns:
            UploadResult with bucket, key, url, size, content_type, metadata

        Raises:
            StorageError: If upload fails
        """
        raise NotImplementedError

    @abstractmethod
    async def download(self, bucket: str, key: str) -> bytes:
        """Download a file from storage.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket

        Returns:
            File content as bytes

        Raises:
            StorageError: If download fails or file not found
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, bucket: str, key: str) -> bool:
        """Delete a file from storage.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket

        Returns:
            True if file was deleted, False if file didn't exist

        Raises:
            StorageError: If delete operation fails
        """
        raise NotImplementedError

    @abstractmethod
    async def get_presigned_url(
        self, bucket: str, key: str, expires_in: int = 3600
    ) -> str:
        """Generate a presigned URL for temporary access to a file.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket
            expires_in: URL expiration time in seconds (default: 1 hour)

        Returns:
            Presigned URL as string

        Raises:
            StorageError: If URL generation fails
        """
        raise NotImplementedError

    @abstractmethod
    async def list_files(self, bucket: str, prefix: str = "") -> list[FileMetadata]:
        """List files in a bucket with optional prefix filter.

        Args:
            bucket: Bucket name
            prefix: Optional key prefix to filter results

        Returns:
            List of FileMetadata objects

        Raises:
            StorageError: If listing fails
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if storage backend is healthy and accessible.

        Returns:
            True if storage is operational, False otherwise.

        Note:
            Default implementation returns True. Backends should override
            to perform actual health checks (e.g., list buckets, ping endpoint).
        """
        return True

    async def __aenter__(self) -> Self:
        """Enter async context manager.

        Returns:
            Self for use in async with statements.
        """
        return self

    async def __aexit__(  # noqa: B027
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager.

        Default implementation does nothing. Subclasses can override
        to perform cleanup (e.g., close connections, cleanup temporary files).
        """
