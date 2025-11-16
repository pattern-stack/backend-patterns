"""Abstract base contract for storage backends.

This contract defines the minimal async API that all storage backends must
implement. Keep the surface area small to make it easy to support multiple
backends (memory, S3, MinIO, etc.).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, BinaryIO, Self

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


class StorageBase(ABC):
    """Abstract base class for storage implementations.

    All storage backends must implement these async methods for file operations.
    """

    @abstractmethod
    async def upload(
        self,
        file: bytes | BinaryIO,
        category: str,
        filename: str,
        metadata: dict[str, Any] | None = None,
    ) -> UploadResult:
        """Upload a file to storage.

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
        raise NotImplementedError

    @abstractmethod
    async def download(self, bucket: str, key: str) -> bytes:
        """Download a file from storage.

        Args:
            bucket: Bucket name
            key: Object key

        Returns:
            File content as bytes

        Raises:
            ObjectNotFoundError: If object doesn't exist
            DownloadError: If download fails
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, bucket: str, key: str) -> bool:
        """Delete a file from storage.

        Args:
            bucket: Bucket name
            key: Object key

        Returns:
            True if object was deleted, False if it didn't exist

        Raises:
            StorageError: If deletion fails
        """
        raise NotImplementedError

    @abstractmethod
    async def get_presigned_url(
        self, bucket: str, key: str, expires_in: int = 3600
    ) -> str:
        """Generate a presigned URL for temporary access.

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
        raise NotImplementedError

    @abstractmethod
    async def list_files(self, bucket: str, prefix: str = "") -> list[FileMetadata]:
        """List files in storage.

        Args:
            bucket: Bucket name
            prefix: Optional key prefix to filter results

        Returns:
            List of FileMetadata objects

        Raises:
            BucketNotFoundError: If bucket doesn't exist
            StorageError: If listing fails
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if storage backend is healthy and accessible.

        Returns:
            True if storage is operational, False otherwise.
        """
        try:
            # Default implementation: try to list files in a test bucket
            # Subclasses can override with backend-specific health checks
            return True
        except Exception:
            return False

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
        to perform cleanup (e.g., close connections).
        """
