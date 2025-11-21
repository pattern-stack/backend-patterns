"""S3/MinIO storage backend implementing StorageBase.

Supports AWS S3 and S3-compatible storage (MinIO, etc.).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ObjectNotFoundError,
    StorageError,
)

if TYPE_CHECKING:
    from types import TracebackType

logger = get_logger(__name__)


class S3Storage(StorageBase):
    """S3-backed object storage using aioboto3."""

    def __init__(
        self,
        endpoint_url: str | None = None,
        access_key: str | None = None,
        secret_key: str | None = None,
        bucket_mappings: dict[str, str] | None = None,
    ) -> None:
        """Initialize S3 storage backend.

        Args:
            endpoint_url: S3 endpoint URL (None for AWS, or MinIO URL)
            access_key: AWS access key ID
            secret_key: AWS secret access key
            bucket_mappings: Map of category -> bucket name (e.g., {'attachments': 'uploads'})
        """
        super().__init__()
        settings = get_settings()

        # S3 configuration (using new STORAGE_* settings)
        self._endpoint_url = endpoint_url or getattr(settings, "STORAGE_ENDPOINT", None)
        self._access_key = access_key or getattr(
            settings, "STORAGE_ACCESS_KEY", "minioadmin"
        )
        self._secret_key = secret_key or getattr(
            settings, "STORAGE_SECRET_KEY", "minioadmin"
        )
        self._region = getattr(settings, "STORAGE_REGION", "us-east-1")

        # Bucket routing configuration
        self._bucket_mappings = bucket_mappings or getattr(
            settings,
            "STORAGE_BUCKET_MAPPINGS",
            {
                "attachments": "uploads",
                "templates": "sales-patterns",
                "exports": "test-data",
            },
        )

        # Lazy-load aioboto3
        try:
            import aioboto3  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "aioboto3 is required for S3 backend. Install with: pip install aioboto3"
            ) from exc

        self._session: Any = None
        self._client: Any = None

    def _get_bucket(self, category: str) -> str:
        """Get bucket name for a category.

        Args:
            category: Category name (e.g., 'attachments')

        Returns:
            Bucket name

        Raises:
            BucketNotFoundError: If category has no bucket mapping
        """
        bucket = self._bucket_mappings.get(category)
        if not bucket:
            raise BucketNotFoundError(
                f"No bucket mapping for category '{category}'. "
                f"Available categories: {list(self._bucket_mappings.keys())}"
            )
        return bucket

    async def _ensure_client(self) -> Any:
        """Ensure S3 client is initialized (lazy initialization)."""
        if self._client is not None:
            return self._client

        import aioboto3

        # Create session
        self._session = aioboto3.Session()

        # Create client
        self._client = await self._session.client(
            "s3",
            endpoint_url=self._endpoint_url,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
            region_name=self._region,
        ).__aenter__()

        return self._client

    async def upload(
        self,
        file_data: bytes,
        object_key: str,
        category: str = "attachments",
        metadata: dict[str, str] | None = None,
        content_type: str | None = None,
    ) -> str:
        """Upload a file to S3/MinIO."""
        bucket = self._get_bucket(category)
        client = await self._ensure_client()

        try:
            kwargs: dict[str, Any] = {
                "Bucket": bucket,
                "Key": object_key,
                "Body": file_data,
            }

            if metadata:
                kwargs["Metadata"] = metadata

            # Auto-detect content type if not provided
            if not content_type:
                import mimetypes

                content_type, _ = mimetypes.guess_type(object_key)

            if content_type:
                kwargs["ContentType"] = content_type

            await client.put_object(**kwargs)
            logger.debug(f"Uploaded {object_key} to {bucket}/{object_key}")
            return object_key

        except Exception as exc:
            if "NoSuchBucket" in str(exc):
                raise BucketNotFoundError(
                    f"Bucket '{bucket}' does not exist for category '{category}'"
                ) from exc
            logger.error(f"Failed to upload {object_key} to {bucket}: {exc}")
            raise StorageError(f"Upload failed: {exc}") from exc

    async def download(self, object_key: str, category: str = "attachments") -> bytes:
        """Download a file from S3/MinIO."""
        bucket = self._get_bucket(category)
        client = await self._ensure_client()

        try:
            response = await client.get_object(Bucket=bucket, Key=object_key)
            # Read the streaming body
            file_data: bytes = await response["Body"].read()
            logger.debug(
                f"Downloaded {object_key} from {bucket} ({len(file_data)} bytes)"
            )
            return file_data

        except Exception as exc:
            if "NoSuchKey" in str(exc):
                raise ObjectNotFoundError(
                    f"Object '{object_key}' not found in bucket '{bucket}'"
                ) from exc
            if "NoSuchBucket" in str(exc):
                raise BucketNotFoundError(
                    f"Bucket '{bucket}' does not exist for category '{category}'"
                ) from exc
            logger.error(f"Failed to download {object_key} from {bucket}: {exc}")
            raise StorageError(f"Download failed: {exc}") from exc

    async def delete(self, object_key: str, category: str = "attachments") -> bool:
        """Delete a file from S3/MinIO."""
        bucket = self._get_bucket(category)
        client = await self._ensure_client()

        try:
            # Check if object exists first
            try:
                await client.head_object(Bucket=bucket, Key=object_key)
            except Exception as exc:
                if (
                    "NoSuchKey" in str(exc)
                    or "404" in str(exc)
                    or "Not Found" in str(exc)
                ):
                    return False
                if "NoSuchBucket" in str(exc):
                    raise BucketNotFoundError(
                        f"Bucket '{bucket}' does not exist for category '{category}'"
                    ) from exc
                raise

            # Delete the object
            await client.delete_object(Bucket=bucket, Key=object_key)
            logger.debug(f"Deleted {object_key} from {bucket}")
            return True

        except BucketNotFoundError:
            # Re-raise BucketNotFoundError without wrapping
            raise
        except Exception as exc:
            logger.error(f"Failed to delete {object_key} from {bucket}: {exc}")
            raise StorageError(f"Delete failed: {exc}") from exc

    async def list_files(
        self,
        category: str = "attachments",
        prefix: str = "",
        max_keys: int = 1000,
    ) -> list[dict[str, Any]]:
        """List files in a bucket."""
        bucket = self._get_bucket(category)
        client = await self._ensure_client()

        try:
            kwargs: dict[str, Any] = {
                "Bucket": bucket,
                "MaxKeys": max_keys,
            }

            if prefix:
                kwargs["Prefix"] = prefix

            response = await client.list_objects_v2(**kwargs)

            if "Contents" not in response:
                return []

            files = []
            for obj in response["Contents"]:
                files.append(
                    {
                        "key": obj["Key"],
                        "size": obj["Size"],
                        "last_modified": obj["LastModified"],
                    }
                )

            logger.debug(
                f"Listed {len(files)} files from {bucket} with prefix '{prefix}'"
            )
            return files

        except Exception as exc:
            if "NoSuchBucket" in str(exc):
                raise BucketNotFoundError(
                    f"Bucket '{bucket}' does not exist for category '{category}'"
                ) from exc
            logger.error(f"Failed to list files in {bucket}: {exc}")
            raise StorageError(f"List failed: {exc}") from exc

    async def get_presigned_url(
        self,
        object_key: str,
        category: str = "attachments",
        expires_in: int = 3600,
        content_disposition: str | None = None,
    ) -> str:
        """Generate a presigned URL for temporary access."""
        bucket = self._get_bucket(category)
        client = await self._ensure_client()

        try:
            params: dict[str, Any] = {
                "Bucket": bucket,
                "Key": object_key,
            }

            if content_disposition:
                params["ResponseContentDisposition"] = content_disposition

            url: str = await client.generate_presigned_url(
                "get_object",
                Params=params,
                ExpiresIn=expires_in,
            )

            logger.debug(
                f"Generated presigned URL for {bucket}/{object_key} (expires in {expires_in}s)"
            )
            return url

        except Exception as exc:
            logger.error(f"Failed to generate presigned URL for {object_key}: {exc}")
            raise StorageError(f"Presigned URL generation failed: {exc}") from exc

    async def health_check(self) -> bool:
        """Check if S3/MinIO is accessible."""
        try:
            client = await self._ensure_client()
            # Try to list buckets as a health check
            await client.list_buckets()
            return True
        except Exception as exc:
            logger.warning(f"Storage health check failed: {exc}")
            return False

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit context manager.

        Note: For singleton instances, we skip cleanup to avoid closing
        shared resources. The client will be cleaned up at process exit.
        """
        # Singleton should not close shared resources in context manager
        # The client will be cleaned up naturally at process exit
        logger.debug(
            "Context manager exit called - skipping cleanup for singleton safety"
        )
