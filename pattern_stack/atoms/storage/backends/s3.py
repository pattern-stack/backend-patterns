"""S3/MinIO storage backend using aioboto3."""

from __future__ import annotations

import asyncio
import mimetypes
from typing import TYPE_CHECKING, Any, Self, cast

if TYPE_CHECKING:
    from types import TracebackType

import aioboto3
from botocore.exceptions import BotoCoreError, ClientError

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ConnectionError,
    DownloadError,
    ObjectNotFoundError,
    UploadError,
)
from pattern_stack.atoms.storage.schemas import UploadResult

logger = get_logger(__name__)


class S3Storage(StorageBase):
    """S3/MinIO backend for storage subsystem using aioboto3.

    Supports both AWS S3 and MinIO with custom endpoint configuration.
    Implements retry logic with exponential backoff for transient failures.
    """

    def __init__(
        self,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        region: str | None = None,
        use_ssl: bool | None = None,
    ) -> None:
        """Initialize S3 storage backend.

        Args:
            endpoint_url: Custom S3 endpoint (for MinIO). If None, uses AWS S3.
            access_key: AWS access key ID. If None, uses settings.
            secret_key: AWS secret access key. If None, uses settings.
            region: AWS region. If None, uses settings.
            use_ssl: Whether to use SSL. If None, uses settings.
        """
        super().__init__()
        settings = get_settings()

        self._endpoint_url = endpoint_url or settings.STORAGE_ENDPOINT
        self._access_key = access_key or settings.STORAGE_ACCESS_KEY
        self._secret_key = secret_key or settings.STORAGE_SECRET_KEY
        self._region = region or settings.STORAGE_REGION
        self._use_ssl = use_ssl if use_ssl is not None else settings.STORAGE_USE_SSL

        # aioboto3 session (lazy initialization)
        self._session = aioboto3.Session()
        self._client: Any = None  # S3 client created in __aenter__

    async def __aenter__(self) -> Self:
        """Enter async context manager, creating S3 client."""
        self._client = await self._session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
            region_name=self._region,
            use_ssl=self._use_ssl,
        ).__aenter__()
        logger.debug("S3Storage: Created S3 client")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager, closing S3 client."""
        if self._client:
            await self._client.__aexit__(exc_type, exc_val, exc_tb)
            logger.debug("S3Storage: Closed S3 client")

    def _detect_content_type(self, filename: str) -> str:
        """Detect content type from filename extension.

        Args:
            filename: File name to detect content type from.

        Returns:
            MIME type string (defaults to 'application/octet-stream').
        """
        content_type, _ = mimetypes.guess_type(filename)
        return content_type or "application/octet-stream"

    async def _validate_bucket(self, bucket: str) -> None:
        """Validate that bucket exists.

        Args:
            bucket: Bucket name to validate.

        Raises:
            BucketNotFoundError: If bucket does not exist.
        """
        try:
            await self._client.head_bucket(Bucket=bucket)
        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("404", "NoSuchBucket"):
                raise BucketNotFoundError(bucket) from e
            logger.warning(f"Bucket validation failed for '{bucket}': {e}")
            raise

    async def _retry_with_backoff(
        self,
        operation: Any,  # Callable coroutine
        max_retries: int = 3,
        base_delay: float = 1.0,
    ) -> Any:
        """Retry operation with exponential backoff.

        Args:
            operation: Async callable to retry.
            max_retries: Maximum number of retry attempts.
            base_delay: Base delay in seconds (doubles each retry).

        Returns:
            Result of operation.

        Raises:
            Exception from operation if all retries exhausted.
        """
        for attempt in range(max_retries):
            try:
                return await operation()
            except (ClientError, BotoCoreError) as e:
                if attempt == max_retries - 1:
                    # Last attempt, re-raise
                    raise
                delay = base_delay * (2**attempt)
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries} failed, "
                    f"retrying in {delay}s: {e}"
                )
                await asyncio.sleep(delay)
        return None  # All retries exhausted without success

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
            key: Object key (path in bucket).
            content: File content as bytes.
            filename: Optional filename for content-type detection.
            metadata: Optional metadata dict.

        Returns:
            UploadResult with bucket, key, URL, size, content_type.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            UploadError: If upload fails.
            ConnectionError: If connection to S3 fails.
        """
        # Validate bucket exists
        await self._validate_bucket(bucket)

        # Detect content type
        content_type = self._detect_content_type(filename or key)

        # Prepare upload parameters
        upload_params: dict[str, Any] = {
            "Bucket": bucket,
            "Key": key,
            "Body": content,
            "ContentType": content_type,
        }

        if metadata:
            upload_params["Metadata"] = metadata

        # Upload with retry logic
        try:

            async def _upload() -> None:
                await self._client.put_object(**upload_params)

            await self._retry_with_backoff(_upload)

            # Construct result
            size = len(content)
            url = f"{self._endpoint_url or 'https://s3.amazonaws.com'}/{bucket}/{key}"

            return UploadResult(
                bucket=bucket,
                key=key,
                url=url,
                size=size,
                content_type=content_type,
                metadata=metadata or {},
            )

        except BucketNotFoundError:
            raise
        except ClientError as e:
            logger.error(f"Upload failed for {bucket}/{key}: {e}")
            raise UploadError(f"Failed to upload to {bucket}/{key}") from e
        except BotoCoreError as e:
            logger.error(f"Connection error during upload to {bucket}/{key}: {e}")
            raise ConnectionError(f"Connection error: {e}") from e

    async def download(self, bucket: str, key: str) -> bytes:
        """Download file from S3.

        Args:
            bucket: Source bucket name.
            key: Object key to download.

        Returns:
            File content as bytes.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            ObjectNotFoundError: If object does not exist.
            DownloadError: If download fails.
            ConnectionError: If connection to S3 fails.
        """
        try:

            async def _download() -> bytes:
                response = await self._client.get_object(Bucket=bucket, Key=key)
                # Read bytes from streaming body
                async with response["Body"] as stream:
                    data = await stream.read()
                    return cast(bytes, data)

            result = await self._retry_with_backoff(_download)
            return cast(bytes, result)

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("NoSuchKey", "404"):
                raise ObjectNotFoundError(bucket, key) from e
            if error_code in ("NoSuchBucket",):
                raise BucketNotFoundError(bucket) from e
            logger.error(f"Download failed for {bucket}/{key}: {e}")
            raise DownloadError(f"Failed to download from {bucket}/{key}") from e
        except BotoCoreError as e:
            logger.error(f"Connection error during download from {bucket}/{key}: {e}")
            raise ConnectionError(f"Connection error: {e}") from e

    async def delete(self, bucket: str, key: str) -> bool:
        """Delete file from S3.

        Args:
            bucket: Source bucket name.
            key: Object key to delete.

        Returns:
            True if delete successful (S3 returns success even if object doesn't exist).

        Raises:
            BucketNotFoundError: If bucket does not exist.
            ConnectionError: If connection to S3 fails.
        """
        try:

            async def _delete() -> None:
                await self._client.delete_object(Bucket=bucket, Key=key)

            await self._retry_with_backoff(_delete)
            return True

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code in ("NoSuchBucket",):
                raise BucketNotFoundError(bucket) from e
            logger.error(f"Delete failed for {bucket}/{key}: {e}")
            # Don't raise for delete - S3 delete is idempotent
            return True
        except BotoCoreError as e:
            logger.error(f"Connection error during delete of {bucket}/{key}: {e}")
            raise ConnectionError(f"Connection error: {e}") from e
