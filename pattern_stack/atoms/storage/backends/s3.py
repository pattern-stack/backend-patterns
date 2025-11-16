"""S3 storage backend implementation (minimal version for testing)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self

from pattern_stack.atoms.storage.base import StorageBase

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.config.settings import Settings
    from pattern_stack.atoms.storage.schemas import UploadResult


class S3Storage(StorageBase):
    """S3-compatible storage backend.

    This is a minimal implementation to support factory testing.
    Full implementation will be added in BE-156.
    """

    def __init__(self, settings: Settings) -> None:
        """Initialize S3 storage backend.

        Args:
            settings: Application settings containing S3 configuration.
        """
        self.settings = settings

    async def __aenter__(self) -> Self:
        """Enter async context manager.

        Returns:
            Self for use in async with statement.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager.

        Args:
            exc_type: Exception type if an error occurred.
            exc_val: Exception value if an error occurred.
            exc_tb: Exception traceback if an error occurred.
        """

    async def upload(
        self,
        bucket: str,
        key: str,
        content: bytes,
        filename: str | None = None,
        metadata: dict[str, str] | None = None,
    ) -> UploadResult:
        """Upload file to S3.

        Args:
            bucket: Target bucket name.
            key: Object key (path) within the bucket.
            content: File content as bytes.
            filename: Optional filename for content-type detection.
            metadata: Optional metadata to attach to the file.

        Returns:
            UploadResult with bucket, key, URL, size, and content type.
        """
        raise NotImplementedError("Full S3 implementation pending in BE-156")

    async def download(self, bucket: str, key: str) -> bytes:
        """Download file from S3.

        Args:
            bucket: Source bucket name.
            key: Object key to download.

        Returns:
            File content as bytes.
        """
        raise NotImplementedError("Full S3 implementation pending in BE-156")

    async def delete(self, bucket: str, key: str) -> bool:
        """Delete file from S3.

        Args:
            bucket: Source bucket name.
            key: Object key to delete.

        Returns:
            True if deletion successful.
        """
        raise NotImplementedError("Full S3 implementation pending in BE-156")
