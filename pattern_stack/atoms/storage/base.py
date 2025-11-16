"""Storage subsystem base abstract class."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from types import TracebackType

    from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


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
            ConnectionError: If connection to storage backend fails.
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
            ConnectionError: If connection to storage backend fails.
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
            ConnectionError: If connection to storage backend fails.
        """
        ...

    @abstractmethod
    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expires_in: int = 3600,
        response_content_disposition: str | None = None,
    ) -> str:
        """Generate presigned URL for downloading an object.

        Args:
            bucket: Storage bucket name.
            key: Object key (path).
            expires_in: URL expiration time in seconds (default: 3600).
            response_content_disposition: Optional Content-Disposition header.

        Returns:
            Presigned URL string.

        Raises:
            PresignedUrlError: If URL generation fails.
            ObjectNotFoundError: If object doesn't exist.
        """
        ...

    @abstractmethod
    async def list_files(
        self,
        bucket: str,
        prefix: str = "",
        max_results: int | None = None,
    ) -> list[FileMetadata]:
        """List files in a bucket with optional prefix filtering.

        Args:
            bucket: Storage bucket name.
            prefix: Optional prefix to filter results.
            max_results: Maximum number of results to return (None = all).

        Returns:
            List of FileMetadata objects.

        Raises:
            ListFilesError: If listing fails.
            BucketNotFoundError: If bucket doesn't exist.
        """
        ...

    @abstractmethod
    def list_files_paginated(
        self,
        bucket: str,
        prefix: str = "",
        page_size: int = 1000,
    ) -> AsyncIterator[FileMetadata]:
        """Async iterator for listing files in large buckets.

        Args:
            bucket: Storage bucket name.
            prefix: Optional prefix to filter results.
            page_size: Number of objects per page.

        Yields:
            FileMetadata objects one at a time.

        Raises:
            ListFilesError: If listing fails.
            BucketNotFoundError: If bucket doesn't exist.
        """
        ...
