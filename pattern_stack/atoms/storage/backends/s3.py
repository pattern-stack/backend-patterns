"""S3-compatible storage backend implementation."""

from __future__ import annotations

import mimetypes
from typing import TYPE_CHECKING, Any, Self

from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    DownloadError,
    ListFilesError,
    MetadataError,
    ObjectNotFoundError,
    PresignedUrlError,
    StorageError,
    UploadError,
)
from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from types import TracebackType

logger = get_logger(__name__)


class S3Storage(StorageBase):
    """S3-compatible storage backend using aioboto3.

    Supports S3, MinIO, and other S3-compatible storage services.
    """

    def __init__(
        self,
        endpoint_url: str,
        access_key: str,
        secret_key: str,
        region: str = "us-east-1",
        use_ssl: bool = True,
    ) -> None:
        """Initialize S3 storage backend.

        Args:
            endpoint_url: S3 endpoint URL (e.g., http://localhost:9000 for MinIO).
            access_key: AWS access key or MinIO access key.
            secret_key: AWS secret key or MinIO secret key.
            region: AWS region (default: us-east-1).
            use_ssl: Whether to use SSL/TLS (default: True).
        """
        self._endpoint_url = endpoint_url
        self._access_key = access_key
        self._secret_key = secret_key
        self._region = region
        self._use_ssl = use_ssl
        self._client: Any = None
        self._session: Any = None

    async def __aenter__(self) -> Self:
        """Enter async context manager and initialize S3 client."""
        try:
            import aioboto3
        except ImportError as e:
            raise StorageError(
                "aioboto3 not installed. Install with: pip install aioboto3"
            ) from e

        self._session = aioboto3.Session(
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
        )

        self._client = await self._session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            region_name=self._region,
            use_ssl=self._use_ssl,
        ).__aenter__()

        logger.debug(f"S3 storage client initialized: {self._endpoint_url}")
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager and cleanup S3 client."""
        if self._client:
            try:
                await self._client.__aexit__(exc_type, exc_val, exc_tb)
                logger.debug("S3 storage client closed")
            except Exception as e:
                logger.warning(f"Error closing S3 client: {e}")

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

        Raises:
            BucketNotFoundError: If bucket does not exist.
            UploadError: If upload fails.
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        # Determine content type
        content_type = "application/octet-stream"
        if filename:
            guessed_type, _ = mimetypes.guess_type(filename)
            if guessed_type:
                content_type = guessed_type

        # Validate metadata if provided
        validated_metadata: dict[str, str] = {}
        if metadata:
            validated_metadata = self._validate_metadata(metadata)

        try:
            # Build put_object parameters
            params: dict[str, Any] = {
                "Bucket": bucket,
                "Key": key,
                "Body": content,
                "ContentType": content_type,
            }

            # Add metadata if present
            if validated_metadata:
                params["Metadata"] = validated_metadata

            # Upload to S3
            await self._client.put_object(**params)

            # Build result URL
            url = f"{self._endpoint_url}/{bucket}/{key}"

            logger.debug(f"Uploaded file to {bucket}/{key}, size={len(content)} bytes")

            return UploadResult(
                bucket=bucket,
                key=key,
                url=url,
                size=len(content),
                content_type=content_type,
                metadata=validated_metadata,
            )

        except self._client.exceptions.NoSuchBucket:
            raise BucketNotFoundError(bucket) from None
        except Exception as e:
            logger.warning(f"Failed to upload file to {bucket}/{key}: {e}")
            raise UploadError(f"Upload failed: {e}") from e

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
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        try:
            response = await self._client.get_object(Bucket=bucket, Key=key)
            content: bytes = await response["Body"].read()

            logger.debug(
                f"Downloaded file from {bucket}/{key}, size={len(content)} bytes"
            )
            return content

        except self._client.exceptions.NoSuchBucket:
            raise BucketNotFoundError(bucket) from None
        except self._client.exceptions.NoSuchKey:
            raise ObjectNotFoundError(bucket, key) from None
        except Exception as e:
            logger.warning(f"Failed to download file from {bucket}/{key}: {e}")
            raise DownloadError(f"Download failed: {e}") from e

    async def delete(self, bucket: str, key: str) -> bool:
        """Delete file from S3.

        Args:
            bucket: Source bucket name.
            key: Object key to delete.

        Returns:
            True if deletion successful.

        Raises:
            BucketNotFoundError: If bucket does not exist.
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        try:
            await self._client.delete_object(Bucket=bucket, Key=key)
            logger.debug(f"Deleted file from {bucket}/{key}")
            return True

        except self._client.exceptions.NoSuchBucket:
            raise BucketNotFoundError(bucket) from None
        except Exception as e:
            logger.warning(f"Failed to delete file from {bucket}/{key}: {e}")
            return False

    async def get_presigned_url(
        self,
        bucket: str,
        key: str,
        expires_in: int = 3600,
        response_content_disposition: str | None = None,
    ) -> str:
        """Generate presigned URL for downloading an object.

        Args:
            bucket: S3 bucket name.
            key: Object key (path).
            expires_in: URL expiration time in seconds (default: 3600 = 1 hour).
            response_content_disposition: Optional Content-Disposition header
                for download (e.g., 'attachment; filename="file.pdf"').

        Returns:
            Presigned URL string.

        Raises:
            PresignedUrlError: If URL generation fails.
            ObjectNotFoundError: If object doesn't exist.
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        try:
            # Build parameters for presigned URL
            params: dict[str, str] = {
                "Bucket": bucket,
                "Key": key,
            }

            # Add custom response headers if specified
            if response_content_disposition:
                params["ResponseContentDisposition"] = response_content_disposition

            # Generate presigned URL (this is synchronous in boto3)
            url: str = self._client.generate_presigned_url(
                ClientMethod="get_object",
                Params=params,
                ExpiresIn=expires_in,
            )

            logger.debug(
                f"Generated presigned URL for {bucket}/{key}, expires in {expires_in}s"
            )
            return url

        except self._client.exceptions.NoSuchKey:
            raise ObjectNotFoundError(bucket, key) from None
        except Exception as e:
            logger.warning(f"Failed to generate presigned URL for {bucket}/{key}: {e}")
            raise PresignedUrlError(f"Presigned URL generation failed: {e}") from e

    async def list_files(
        self,
        bucket: str,
        prefix: str = "",
        max_results: int | None = None,
    ) -> list[FileMetadata]:
        """List files in a bucket with optional prefix filtering.

        Args:
            bucket: S3 bucket name.
            prefix: Optional prefix to filter results (e.g., "uploads/2024/").
            max_results: Maximum number of results to return (None = all).

        Returns:
            List of FileMetadata objects.

        Raises:
            ListFilesError: If listing fails.
            BucketNotFoundError: If bucket doesn't exist.
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        try:
            results: list[FileMetadata] = []
            continuation_token: str | None = None

            while True:
                # Build list_objects_v2 parameters
                params: dict[str, Any] = {
                    "Bucket": bucket,
                    "Prefix": prefix,
                }

                if continuation_token:
                    params["ContinuationToken"] = continuation_token

                if max_results:
                    remaining = max_results - len(results)
                    if remaining <= 0:
                        break
                    params["MaxKeys"] = min(remaining, 1000)  # S3 max is 1000

                # List objects
                response = await self._client.list_objects_v2(**params)

                # Convert S3 objects to FileMetadata
                if "Contents" in response:
                    for obj in response["Contents"]:
                        file_meta = FileMetadata(
                            key=obj["Key"],
                            size=obj["Size"],
                            content_type=obj.get(
                                "ContentType", "application/octet-stream"
                            ),
                            last_modified=(
                                obj["LastModified"].isoformat()
                                if "LastModified" in obj
                                else None
                            ),
                            etag=obj["ETag"].strip('"') if "ETag" in obj else None,
                        )
                        results.append(file_meta)

                # Check if there are more results
                if response.get("IsTruncated"):
                    continuation_token = response.get("NextContinuationToken")
                else:
                    break

            logger.debug(
                f"Listed {len(results)} files in {bucket} with prefix '{prefix}'"
            )
            return results

        except self._client.exceptions.NoSuchBucket:
            raise BucketNotFoundError(bucket) from None
        except Exception as e:
            logger.warning(f"Failed to list files in {bucket}: {e}")
            raise ListFilesError(f"File listing failed: {e}") from e

    async def list_files_paginated(
        self,
        bucket: str,
        prefix: str = "",
        page_size: int = 1000,
    ) -> AsyncIterator[FileMetadata]:
        """Async iterator for listing files in large buckets.

        Args:
            bucket: S3 bucket name.
            prefix: Optional prefix to filter results.
            page_size: Number of objects per page (max 1000).

        Yields:
            FileMetadata objects one at a time.

        Raises:
            ListFilesError: If listing fails.
            BucketNotFoundError: If bucket doesn't exist.
            StorageError: If client not initialized.
        """
        if not self._client:
            raise StorageError("S3 client not initialized. Use async with context.")

        try:
            continuation_token: str | None = None

            while True:
                # Build list_objects_v2 parameters
                params: dict[str, Any] = {
                    "Bucket": bucket,
                    "Prefix": prefix,
                    "MaxKeys": min(page_size, 1000),
                }

                if continuation_token:
                    params["ContinuationToken"] = continuation_token

                # List objects
                response = await self._client.list_objects_v2(**params)

                # Yield FileMetadata objects one at a time
                if "Contents" in response:
                    for obj in response["Contents"]:
                        file_meta = FileMetadata(
                            key=obj["Key"],
                            size=obj["Size"],
                            content_type=obj.get(
                                "ContentType", "application/octet-stream"
                            ),
                            last_modified=(
                                obj["LastModified"].isoformat()
                                if "LastModified" in obj
                                else None
                            ),
                            etag=obj["ETag"].strip('"') if "ETag" in obj else None,
                        )
                        yield file_meta

                # Check if there are more results
                if response.get("IsTruncated"):
                    continuation_token = response.get("NextContinuationToken")
                else:
                    break

        except self._client.exceptions.NoSuchBucket:
            raise BucketNotFoundError(bucket) from None
        except Exception as e:
            logger.warning(f"Failed to paginate files in {bucket}: {e}")
            raise ListFilesError(f"File pagination failed: {e}") from e

    def _validate_metadata(self, metadata: dict[str, str]) -> dict[str, str]:
        """Validate metadata keys and values.

        S3 metadata keys:
        - Must be valid HTTP header names
        - S3 automatically prefixes with 'x-amz-meta-'
        - Total metadata size limit: 2KB

        Args:
            metadata: Dictionary of metadata key-value pairs.

        Returns:
            Validated metadata dictionary.

        Raises:
            MetadataError: If metadata is invalid.
        """
        if not isinstance(metadata, dict):
            raise MetadataError("Metadata must be a dictionary")

        validated = {}
        for key, value in metadata.items():
            # Validate key
            if not isinstance(key, str) or not key:
                raise MetadataError(f"Invalid metadata key: {key}")

            # Validate value
            if not isinstance(value, str):
                raise MetadataError(f"Metadata value must be string: {key}={value}")

            # Check for invalid characters (basic check)
            if any(char in key for char in ["\n", "\r", "\0"]):
                raise MetadataError(f"Invalid characters in metadata key: {key}")

            validated[key] = value

        # Check total size (approximate, S3 limit is 2KB)
        total_size = sum(len(k) + len(v) for k, v in validated.items())
        if total_size > 2000:  # Leave some margin
            raise MetadataError(
                f"Total metadata size ({total_size} bytes) exceeds limit"
            )

        return validated
