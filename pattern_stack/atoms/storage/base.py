"""Storage subsystem base abstract class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.storage.schemas import UploadResult


class StorageBase(ABC):
    """Abstract base class for storage backends.

    Defines the contract that all storage backends (S3, local filesystem, etc.)
    must implement. Supports async context manager for resource management.
    """

    @abstractmethod
    async def __aenter__(self) -> StorageBase:
        """Enter async context manager.

        Returns:
            Self for use in async with statement.
        """
        ...

    @abstractmethod
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager, cleaning up resources.

        Args:
            exc_type: Exception type if an error occurred.
            exc_val: Exception value if an error occurred.
            exc_tb: Exception traceback if an error occurred.
        """
        ...

    @abstractmethod
    async def upload(
        self,
        bucket: str,
        key: str,
        content: bytes,
        filename: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> UploadResult:
        """Upload file to storage.

        Args:
            bucket: Target bucket/container name.
            key: Object key (path) within the bucket.
            content: File content as bytes.
            filename: Optional filename for content-type detection.
            metadata: Optional metadata to attach to the file.

        Returns:
            UploadResult with bucket, key, URL, size, and content type.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            UploadError: If upload fails.
            StorageConnectionError: If connection to storage backend fails.
        """
        ...

    @abstractmethod
    async def download(self, bucket: str, key: str) -> bytes:
        """Download file from storage.

        Args:
            bucket: Source bucket/container name.
            key: Object key to download.

        Returns:
            File content as bytes.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            ObjectNotFoundError: If object does not exist.
            DownloadError: If download fails.
            StorageConnectionError: If connection to storage backend fails.
        """
        ...

    @abstractmethod
    async def delete(self, bucket: str, key: str) -> bool:
        """Delete file from storage.

        Args:
            bucket: Source bucket/container name.
            key: Object key to delete.

        Returns:
            True if deletion successful.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            StorageConnectionError: If connection to storage backend fails.
        """
        ...
