"""Abstract base contract for storage backends.

This contract defines the async API that all storage backends must implement.
Follows the infrastructure subsystem pattern from atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from types import TracebackType


class StorageBase(ABC):
    """Abstract base class for object storage implementations.

    Provides async operations for uploading, downloading, and managing files
    in object storage (S3, MinIO, etc.).
    """

    @abstractmethod
    async def upload(
        self,
        file_data: bytes,
        object_key: str,
        category: str = "attachments",
        metadata: dict[str, str] | None = None,
        content_type: str | None = None,
    ) -> str:
        """Upload a file to object storage.

        Args:
            file_data: File content as bytes
            object_key: Unique key/path for the object
            category: Category for bucket routing (e.g., 'attachments', 'templates')
            metadata: Optional metadata dict to store with the object
            content_type: Optional content type (e.g., 'image/png')

        Returns:
            The object key of the uploaded file

        Raises:
            BucketNotFoundError: If category maps to non-existent bucket
            StorageError: On upload failure
        """
        raise NotImplementedError

    @abstractmethod
    async def download(self, object_key: str, category: str = "attachments") -> bytes:
        """Download a file from object storage.

        Args:
            object_key: Key/path of the object to download
            category: Category for bucket routing

        Returns:
            File content as bytes

        Raises:
            ObjectNotFoundError: If object doesn't exist
            StorageError: On download failure
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, object_key: str, category: str = "attachments") -> bool:
        """Delete a file from object storage.

        Args:
            object_key: Key/path of the object to delete
            category: Category for bucket routing

        Returns:
            True if deleted, False if object didn't exist

        Raises:
            StorageError: On deletion failure
        """
        raise NotImplementedError

    @abstractmethod
    async def list_files(
        self,
        category: str = "attachments",
        prefix: str = "",
        max_keys: int = 1000,
    ) -> list[dict[str, Any]]:
        """List files in a category/bucket.

        Args:
            category: Category for bucket routing
            prefix: Optional prefix to filter results
            max_keys: Maximum number of results to return

        Returns:
            List of file metadata dicts with keys: 'key', 'size', 'last_modified'

        Raises:
            StorageError: On listing failure
        """
        raise NotImplementedError

    @abstractmethod
    async def get_presigned_url(
        self,
        object_key: str,
        category: str = "attachments",
        expires_in: int = 3600,
        content_disposition: str | None = None,
    ) -> str:
        """Generate a presigned URL for temporary access to an object.

        Args:
            object_key: Key/path of the object
            category: Category for bucket routing
            expires_in: URL expiration time in seconds (default: 1 hour)
            content_disposition: Optional Content-Disposition header value

        Returns:
            Presigned URL string

        Raises:
            ObjectNotFoundError: If object doesn't exist
            StorageError: On URL generation failure
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if storage backend is healthy and accessible.

        Returns:
            True if storage is operational, False otherwise.
        """
        try:
            # Default implementation: try to list files
            await self.list_files(max_keys=1)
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
        to perform cleanup (e.g., close S3 client connections).
        """
