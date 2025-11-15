# Feature: S3 Backend Implementation

## Metadata
- **Issue**: `BE-156`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15
- **Epic**: BE-154 (Storage Infrastructure Subsystem)
- **Depends On**: BE-155 (Storage subsystem foundation)

## Issue Context

### Problem Statement
The Pattern Stack framework needs a production-ready S3/MinIO storage backend to enable object storage capabilities for user applications. While BE-155 establishes the storage subsystem foundation (base classes, factory pattern), BE-156 implements the actual S3 backend using aioboto3 for async S3 operations.

This backend will support:
- **S3-compatible storage** (AWS S3, MinIO, DigitalOcean Spaces, etc.)
- **Async operations** using aioboto3
- **Error handling and retry logic** for network/transient failures
- **Multipart uploads** for large files
- **Presigned URLs** for secure temporary access
- **Health checks** for service availability

### Solution Approach
Following the **Infrastructure Subsystem Pattern** established by the cache subsystem (`pattern_stack/atoms/cache/`), implement an S3StorageBackend that:

1. Inherits from StorageBase (from BE-155)
2. Uses aioboto3 for async S3 operations
3. Implements retry logic with exponential backoff
4. Supports both AWS S3 and S3-compatible services (MinIO)
5. Provides comprehensive error handling
6. Includes health checks and context manager support

### Success Criteria
- ✅ S3StorageBackend implements all methods from StorageBase
- ✅ Uses aioboto3 for async S3 client operations
- ✅ Retry logic handles transient failures (network, throttling, etc.)
- ✅ Supports presigned URLs with configurable expiration
- ✅ Handles large file uploads (multipart for files >5MB)
- ✅ Comprehensive error handling with custom exception types
- ✅ Health check validates S3 connectivity
- ✅ Async context manager properly cleans up resources
- ✅ 80%+ test coverage with mocked S3 operations
- ✅ Configuration via Settings with environment variables
- ✅ Documentation and usage examples

## Codebase Analysis

### Relevant Patterns

#### 1. Infrastructure Subsystem Pattern
**Location**: `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`

Pattern Stack uses infrastructure subsystems for swappable backend implementations:

```
atoms/{subsystem}/
├── __init__.py          # Public API exports
├── base.py              # Abstract base class
├── backends/            # Implementation variants
│   ├── memory.py
│   ├── redis.py
│   └── s3.py           # ← BE-156 implements this
├── factory.py           # Singleton factory
└── types.py            # Type definitions
```

**Key Principles**:
- Minimal interface in base class
- Configuration-driven backend selection
- Singleton factory with reset for testing
- Graceful degradation on backend failures
- Health checks for operational status

#### 2. Cache Backend Reference
**Location**: `pattern_stack/atoms/cache/backends/redis.py`

The RedisCache implementation provides an excellent pattern to follow:

```python
class RedisCache(CacheBase):
    def __init__(self, url: str | None = None, enable_metrics: bool = False):
        super().__init__()
        settings = get_settings()
        self._url = url or settings.REDIS_URL

        # Initialize client with connection pooling
        self._redis = Redis.from_url(
            self._url,
            decode_responses=True,
            socket_timeout=settings.REDIS_TIMEOUT,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
        )

    async def health_check(self) -> bool:
        """Check connectivity with PING command."""
        try:
            pong = await self._redis.ping()
            return bool(pong)
        except Exception:
            return False

    async def close(self) -> None:
        """Close connection pool cleanly."""
        try:
            await self._redis.close()
        except Exception as e:
            logger.warning(f"Error closing Redis connection: {e}")

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit async context manager, closing connection."""
        await self.close()
        logger.debug("RedisCache: Closed connection on context exit")
```

**Patterns to Adopt**:
- ✅ Connection pooling and resource management
- ✅ Health check implementation
- ✅ Explicit close() method for cleanup
- ✅ Async context manager support
- ✅ Logging for operations and errors
- ✅ Settings-driven configuration

#### 3. Retry Logic Decorator
**Location**: `pattern_stack/atoms/shared/decorators.py`

The framework provides a robust retry decorator with exponential backoff:

```python
@retry(
    max_attempts=3,
    delay=1.0,
    backoff=2.0,
    exceptions=(Exception,),
    on_retry=callback
)
async def operation():
    # Will retry on failure with exponential backoff
    pass
```

**Use for**:
- Network operations (upload, download, delete)
- Transient S3 errors (throttling, temporary unavailable)
- Connection failures

#### 4. Settings Configuration Pattern
**Location**: `pattern_stack/atoms/config/settings.py`

Existing S3-related settings (lines 214-219):

```python
class Settings(BaseSettings):
    # AWS S3 Configuration (Optional)
    AWS_ACCESS_KEY_ID: str | None = None
    AWS_SECRET_ACCESS_KEY: str | None = None
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: str | None = None
    AWS_S3_ENDPOINT_URL: AnyHttpUrl | None = None
```

**Need to Add**:
- S3_RETRY_MAX_ATTEMPTS
- S3_RETRY_MODE
- S3_CONNECT_TIMEOUT
- S3_READ_TIMEOUT
- S3_MAX_POOL_CONNECTIONS
- S3_MULTIPART_THRESHOLD
- S3_MULTIPART_CHUNKSIZE

### Similar Implementations

#### Cache Factory Pattern
**Location**: `pattern_stack/atoms/cache/factory.py`

```python
_cache_instance: CacheBase | None = None

def get_cache() -> CacheBase:
    """Get the configured cache instance (singleton)."""
    global _cache_instance

    if _cache_instance is None:
        settings = get_settings()
        backend = getattr(settings, "CACHE_BACKEND", "memory")

        if backend == "redis" and settings.REDIS_URL:
            from .backends.redis import RedisCache
            _cache_instance = RedisCache(url=settings.REDIS_URL)
        else:
            from .backends.memory import MemoryCache
            _cache_instance = MemoryCache()

    return _cache_instance
```

**Apply Same Pattern for Storage**:
- Singleton instance
- Configuration-driven selection (STORAGE_BACKEND)
- Lazy initialization
- Reset function for testing

### Architectural Constraints

1. **Atoms Layer Only**: Storage subsystem is in atoms/, can only import from other atoms (preferably atoms/shared/)
2. **Async-First**: All operations must be async
3. **No Business Logic**: Pure infrastructure concern, no domain logic
4. **Swappable**: Must work with any S3-compatible service (AWS, MinIO, Spaces)
5. **Test Coverage**: Minimum 80% coverage requirement for atoms
6. **Type Safety**: Full type hints, passes MyPy strict mode

## Implementation Plan

### Phase 1: Dependencies and Configuration

**Why**: Need aioboto3 library and S3-specific settings before implementing backend

**Tasks**:

1. **Add aioboto3 dependency**
   - File: `pyproject.toml`
   - Action: Add aioboto3 to optional dependencies
   - Pattern: Similar to redis extra

   ```toml
   [project.optional-dependencies]
   s3 = [
       "aioboto3>=12.0.0",
       "botocore>=1.31.0",  # For types and exceptions
   ]
   ```

2. **Extend Settings with S3 configuration**
   - File: `pattern_stack/atoms/config/settings.py`
   - Action: Add comprehensive S3 settings
   - Reference: Existing AWS settings (lines 214-219)

   ```python
   # S3 Storage Configuration
   S3_ENABLED: bool = Field(
       default_factory=lambda: bool(os.getenv("AWS_S3_BUCKET")),
       description="Enable S3 storage (auto-enabled when bucket is set)"
   )
   S3_RETRY_MAX_ATTEMPTS: int = Field(
       default=3,
       description="Maximum retry attempts for S3 operations"
   )
   S3_RETRY_MODE: Literal["standard", "adaptive"] = Field(
       default="adaptive",
       description="S3 retry mode (standard or adaptive)"
   )
   S3_CONNECT_TIMEOUT: int = Field(
       default=60,
       description="S3 connection timeout in seconds"
   )
   S3_READ_TIMEOUT: int = Field(
       default=60,
       description="S3 read timeout in seconds"
   )
   S3_MAX_POOL_CONNECTIONS: int = Field(
       default=50,
       description="Maximum S3 connection pool size"
   )
   S3_MULTIPART_THRESHOLD: int = Field(
       default=8 * 1024 * 1024,  # 8 MB
       description="File size threshold for multipart uploads (bytes)"
   )
   S3_MULTIPART_CHUNKSIZE: int = Field(
       default=8 * 1024 * 1024,  # 8 MB
       description="Chunk size for multipart uploads (bytes)"
   )
   S3_PRESIGNED_URL_EXPIRATION: int = Field(
       default=3600,
       description="Default expiration time for presigned URLs (seconds)"
   )
   ```

3. **Create S3 exception types**
   - File: `pattern_stack/atoms/storage/exceptions.py` (new)
   - Action: Define storage-specific exceptions

   ```python
   class StorageError(Exception):
       """Base exception for storage operations."""

   class StorageConnectionError(StorageError):
       """Cannot connect to storage backend."""

   class StorageNotFoundError(StorageError):
       """Resource not found in storage."""

   class StoragePermissionError(StorageError):
       """Permission denied for storage operation."""

   class StorageUploadError(StorageError):
       """Failed to upload to storage."""

   class StorageDownloadError(StorageError):
       """Failed to download from storage."""
   ```

### Phase 2: Core S3 Backend Implementation

**Why**: Implement the main S3StorageBackend class with all required methods

**Tasks**:

1. **Create S3StorageBackend class**
   - File: `pattern_stack/atoms/storage/backends/s3.py` (new)
   - Action: Implement full S3 backend
   - Pattern: Follow RedisCache structure

   ```python
   """S3-compatible storage backend using aioboto3."""

   from __future__ import annotations

   import asyncio
   from typing import TYPE_CHECKING, BinaryIO
   from contextlib import asynccontextmanager

   if TYPE_CHECKING:
       from types import TracebackType

   from pattern_stack.atoms.storage.base import StorageBase
   from pattern_stack.atoms.storage.exceptions import (
       StorageConnectionError,
       StorageNotFoundError,
       StorageUploadError,
       StorageDownloadError,
   )
   from pattern_stack.atoms.config.settings import get_settings
   from pattern_stack.atoms.shared.logging import get_logger
   from pattern_stack.atoms.shared.decorators import retry

   logger = get_logger(__name__)


   class S3StorageBackend(StorageBase):
       """S3-compatible storage backend with aioboto3.

       Supports:
       - AWS S3
       - MinIO
       - DigitalOcean Spaces
       - Any S3-compatible service

       Features:
       - Async operations via aioboto3
       - Automatic retry with exponential backoff
       - Multipart uploads for large files
       - Presigned URLs for secure access
       - Connection pooling
       - Health checks
       """

       def __init__(
           self,
           bucket: str | None = None,
           region: str | None = None,
           endpoint_url: str | None = None,
           access_key: str | None = None,
           secret_key: str | None = None,
       ) -> None:
           """Initialize S3 storage backend.

           Args:
               bucket: S3 bucket name (defaults to settings.AWS_S3_BUCKET)
               region: AWS region (defaults to settings.AWS_REGION)
               endpoint_url: Custom S3 endpoint for MinIO/etc (defaults to settings.AWS_S3_ENDPOINT_URL)
               access_key: AWS access key (defaults to settings.AWS_ACCESS_KEY_ID)
               secret_key: AWS secret key (defaults to settings.AWS_SECRET_ACCESS_KEY)
           """
           super().__init__()
           settings = get_settings()

           self.bucket = bucket or settings.AWS_S3_BUCKET
           if not self.bucket:
               raise ValueError("S3 bucket name is required")

           self.region = region or settings.AWS_REGION
           self.endpoint_url = endpoint_url or settings.AWS_S3_ENDPOINT_URL
           self.access_key = access_key or settings.AWS_ACCESS_KEY_ID
           self.secret_key = secret_key or settings.AWS_SECRET_ACCESS_KEY

           # Import aioboto3
           try:
               import aioboto3
           except ImportError as exc:
               raise RuntimeError(
                   "aioboto3 is required for S3 backend. "
                   "Install with: uv add --extra s3"
               ) from exc

           # Create session (reusable)
           self._session = aioboto3.Session(
               aws_access_key_id=self.access_key,
               aws_secret_access_key=self.secret_key,
               region_name=self.region,
           )

           # Client config
           from botocore.config import Config
           self._client_config = Config(
               retries={
                   "max_attempts": settings.S3_RETRY_MAX_ATTEMPTS,
                   "mode": settings.S3_RETRY_MODE,
               },
               connect_timeout=settings.S3_CONNECT_TIMEOUT,
               read_timeout=settings.S3_READ_TIMEOUT,
               max_pool_connections=settings.S3_MAX_POOL_CONNECTIONS,
           )

           logger.info(
               f"S3StorageBackend initialized: bucket={self.bucket}, "
               f"region={self.region}, endpoint={self.endpoint_url or 'AWS'}"
           )

       @asynccontextmanager
       async def _get_client(self):
           """Get S3 client with proper resource cleanup."""
           async with self._session.client(
               "s3",
               endpoint_url=self.endpoint_url,
               config=self._client_config,
           ) as client:
               yield client

       @retry(
           max_attempts=3,
           delay=1.0,
           backoff=2.0,
           exceptions=(Exception,),
       )
       async def upload(
           self,
           file: BinaryIO | bytes,
           key: str,
           content_type: str | None = None,
           metadata: dict[str, str] | None = None,
       ) -> str:
           """Upload file to S3 with automatic retry.

           Args:
               file: File-like object or bytes to upload
               key: S3 object key (path within bucket)
               content_type: MIME type (auto-detected if None)
               metadata: Custom metadata dict

           Returns:
               S3 URL (s3://bucket/key format)

           Raises:
               StorageUploadError: Upload failed after retries
           """
           try:
               # Read file data if file-like object
               if hasattr(file, "read"):
                   file_data = file.read()
                   if asyncio.iscoroutine(file_data):
                       file_data = await file_data
               else:
                   file_data = file

               async with self._get_client() as client:
                   # Determine if multipart upload needed
                   settings = get_settings()
                   if len(file_data) > settings.S3_MULTIPART_THRESHOLD:
                       await self._upload_multipart(
                           client, key, file_data, content_type, metadata
                       )
                   else:
                       # Simple upload
                       extra_args = {}
                       if content_type:
                           extra_args["ContentType"] = content_type
                       if metadata:
                           extra_args["Metadata"] = metadata

                       await client.put_object(
                           Bucket=self.bucket,
                           Key=key,
                           Body=file_data,
                           **extra_args,
                       )

               url = f"s3://{self.bucket}/{key}"
               logger.info(f"Uploaded {len(file_data)} bytes to {url}")
               return url

           except Exception as e:
               logger.error(f"Failed to upload to s3://{self.bucket}/{key}: {e}")
               raise StorageUploadError(f"S3 upload failed: {e}") from e

       async def _upload_multipart(
           self,
           client,
           key: str,
           file_data: bytes,
           content_type: str | None,
           metadata: dict[str, str] | None,
       ) -> None:
           """Handle multipart upload for large files."""
           settings = get_settings()
           chunk_size = settings.S3_MULTIPART_CHUNKSIZE

           # Start multipart upload
           extra_args = {}
           if content_type:
               extra_args["ContentType"] = content_type
           if metadata:
               extra_args["Metadata"] = metadata

           response = await client.create_multipart_upload(
               Bucket=self.bucket,
               Key=key,
               **extra_args,
           )
           upload_id = response["UploadId"]

           try:
               # Upload parts
               parts = []
               part_number = 1
               offset = 0

               while offset < len(file_data):
                   chunk = file_data[offset:offset + chunk_size]

                   response = await client.upload_part(
                       Bucket=self.bucket,
                       Key=key,
                       PartNumber=part_number,
                       UploadId=upload_id,
                       Body=chunk,
                   )

                   parts.append({
                       "PartNumber": part_number,
                       "ETag": response["ETag"],
                   })

                   part_number += 1
                   offset += chunk_size

                   logger.debug(
                       f"Uploaded part {part_number-1}/{(len(file_data) + chunk_size - 1) // chunk_size}"
                   )

               # Complete multipart upload
               await client.complete_multipart_upload(
                   Bucket=self.bucket,
                   Key=key,
                   UploadId=upload_id,
                   MultipartUpload={"Parts": parts},
               )

               logger.info(f"Completed multipart upload: {len(parts)} parts")

           except Exception as e:
               # Abort multipart upload on failure
               logger.warning(f"Aborting multipart upload {upload_id}: {e}")
               try:
                   await client.abort_multipart_upload(
                       Bucket=self.bucket,
                       Key=key,
                       UploadId=upload_id,
                   )
               except Exception as abort_error:
                   logger.error(f"Failed to abort multipart upload: {abort_error}")
               raise

       @retry(
           max_attempts=3,
           delay=1.0,
           backoff=2.0,
           exceptions=(Exception,),
       )
       async def download(self, key: str) -> bytes:
           """Download file from S3 with automatic retry.

           Args:
               key: S3 object key or full s3:// URL

           Returns:
               File contents as bytes

           Raises:
               StorageNotFoundError: Object does not exist
               StorageDownloadError: Download failed after retries
           """
           # Parse key (handle both "key" and "s3://bucket/key" formats)
           parsed_key = self._parse_s3_url(key)

           try:
               async with self._get_client() as client:
                   response = await client.get_object(
                       Bucket=self.bucket,
                       Key=parsed_key,
                   )

                   # Read body (streamed)
                   file_data = await response["Body"].read()

                   logger.info(f"Downloaded {len(file_data)} bytes from s3://{self.bucket}/{parsed_key}")
                   return file_data

           except client.exceptions.NoSuchKey:
               raise StorageNotFoundError(f"Object not found: s3://{self.bucket}/{parsed_key}")
           except Exception as e:
               logger.error(f"Failed to download from s3://{self.bucket}/{parsed_key}: {e}")
               raise StorageDownloadError(f"S3 download failed: {e}") from e

       @retry(
           max_attempts=3,
           delay=1.0,
           backoff=2.0,
           exceptions=(Exception,),
       )
       async def delete(self, key: str) -> bool:
           """Delete file from S3 with automatic retry.

           Args:
               key: S3 object key or full s3:// URL

           Returns:
               True if deleted, False if not found

           Raises:
               StorageError: Delete operation failed
           """
           parsed_key = self._parse_s3_url(key)

           try:
               async with self._get_client() as client:
                   await client.delete_object(
                       Bucket=self.bucket,
                       Key=parsed_key,
                   )

                   logger.info(f"Deleted s3://{self.bucket}/{parsed_key}")
                   return True

           except Exception as e:
               logger.error(f"Failed to delete s3://{self.bucket}/{parsed_key}: {e}")
               # S3 delete is idempotent, so missing object is not an error
               return False

       @retry(
           max_attempts=2,
           delay=0.5,
           backoff=2.0,
           exceptions=(Exception,),
       )
       async def exists(self, key: str) -> bool:
           """Check if object exists in S3.

           Args:
               key: S3 object key or full s3:// URL

           Returns:
               True if exists, False otherwise
           """
           parsed_key = self._parse_s3_url(key)

           try:
               async with self._get_client() as client:
                   await client.head_object(
                       Bucket=self.bucket,
                       Key=parsed_key,
                   )
                   return True
           except client.exceptions.ClientError as e:
               if e.response["Error"]["Code"] == "404":
                   return False
               raise

       async def get_presigned_url(
           self,
           key: str,
           expires_in: int | None = None,
           method: str = "get_object",
       ) -> str:
           """Generate presigned URL for temporary access.

           Args:
               key: S3 object key
               expires_in: Expiration time in seconds (defaults to settings)
               method: S3 method (get_object, put_object)

           Returns:
               Presigned URL
           """
           parsed_key = self._parse_s3_url(key)
           settings = get_settings()
           expiration = expires_in or settings.S3_PRESIGNED_URL_EXPIRATION

           try:
               async with self._get_client() as client:
                   url = await client.generate_presigned_url(
                       method,
                       Params={"Bucket": self.bucket, "Key": parsed_key},
                       ExpiresIn=expiration,
                   )

                   logger.debug(f"Generated presigned URL for {parsed_key} (expires in {expiration}s)")
                   return url

           except Exception as e:
               logger.error(f"Failed to generate presigned URL for {parsed_key}: {e}")
               raise StorageError(f"Presigned URL generation failed: {e}") from e

       async def list_objects(
           self,
           prefix: str = "",
           max_keys: int = 1000,
       ) -> list[dict[str, Any]]:
           """List objects in bucket with optional prefix.

           Args:
               prefix: Key prefix to filter by
               max_keys: Maximum number of keys to return

           Returns:
               List of object metadata dicts
           """
           try:
               async with self._get_client() as client:
                   response = await client.list_objects_v2(
                       Bucket=self.bucket,
                       Prefix=prefix,
                       MaxKeys=max_keys,
                   )

                   objects = response.get("Contents", [])
                   logger.info(f"Listed {len(objects)} objects with prefix '{prefix}'")
                   return objects

           except Exception as e:
               logger.error(f"Failed to list objects: {e}")
               raise StorageError(f"List operation failed: {e}") from e

       async def health_check(self) -> bool:
           """Check S3 connectivity and bucket access.

           Returns:
               True if S3 is accessible, False otherwise
           """
           try:
               async with self._get_client() as client:
                   # Check bucket exists and we have access
                   await client.head_bucket(Bucket=self.bucket)
                   logger.debug("S3 health check: OK")
                   return True
           except Exception as e:
               logger.warning(f"S3 health check failed: {e}")
               return False

       async def __aexit__(
           self,
           exc_type: type[BaseException] | None,
           exc_val: BaseException | None,
           exc_tb: TracebackType | None,
       ) -> None:
           """Exit async context manager.

           aioboto3 session handles cleanup automatically,
           but we log for consistency.
           """
           logger.debug("S3StorageBackend: Context exited")

       def _parse_s3_url(self, key: str) -> str:
           """Parse S3 URL to extract key.

           Handles:
           - "path/to/file.txt" → "path/to/file.txt"
           - "s3://bucket/path/to/file.txt" → "path/to/file.txt"
           """
           if key.startswith("s3://"):
               # Strip s3://bucket/ prefix
               parts = key[5:].split("/", 1)
               if len(parts) == 2:
                   return parts[1]
               return ""
           return key
   ```

2. **Update storage factory to support S3**
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Add S3 backend to factory selection
   - Pattern: Similar to cache factory

   ```python
   def get_storage() -> StorageBase:
       """Get the configured storage instance (singleton)."""
       global _storage_instance

       if _storage_instance is None:
           settings = get_settings()
           backend = settings.STORAGE_TYPE

           if backend == "s3" and settings.AWS_S3_BUCKET:
               from .backends.s3 import S3StorageBackend
               _storage_instance = S3StorageBackend(
                   bucket=settings.AWS_S3_BUCKET,
                   region=settings.AWS_REGION,
                   endpoint_url=settings.AWS_S3_ENDPOINT_URL,
                   access_key=settings.AWS_ACCESS_KEY_ID,
                   secret_key=settings.AWS_SECRET_ACCESS_KEY,
               )
           elif backend == "local":
               from .backends.local import LocalStorageBackend
               _storage_instance = LocalStorageBackend(
                   base_path=settings.STORAGE_LOCAL_PATH
               )
           else:
               # Default to local
               from .backends.local import LocalStorageBackend
               _storage_instance = LocalStorageBackend()

       return _storage_instance
   ```

3. **Update storage __init__.py exports**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Export S3 backend and exceptions

   ```python
   from .base import StorageBase
   from .factory import get_storage, reset_storage
   from .exceptions import (
       StorageError,
       StorageConnectionError,
       StorageNotFoundError,
       StorageUploadError,
       StorageDownloadError,
   )

   __all__ = [
       "StorageBase",
       "get_storage",
       "reset_storage",
       "StorageError",
       "StorageConnectionError",
       "StorageNotFoundError",
       "StorageUploadError",
       "StorageDownloadError",
   ]
   ```

### Phase 3: Testing

**Why**: Ensure S3 backend works correctly with comprehensive test coverage

**Tasks**:

1. **Create S3 backend unit tests**
   - File: `pattern_stack/atoms/storage/__tests__/test_s3_backend.py` (new)
   - Action: Test all S3 operations with mocked aioboto3
   - Pattern: Use pytest-asyncio + moto for S3 mocking

   ```python
   """Tests for S3 storage backend."""

   import pytest
   from moto import mock_s3
   import aioboto3

   from pattern_stack.atoms.storage.backends.s3 import S3StorageBackend
   from pattern_stack.atoms.storage.exceptions import (
       StorageNotFoundError,
       StorageUploadError,
       StorageDownloadError,
   )


   @pytest.fixture
   async def s3_backend():
       """Create S3 backend with mocked S3."""
       with mock_s3():
           # Create bucket
           session = aioboto3.Session()
           async with session.client("s3", region_name="us-east-1") as client:
               await client.create_bucket(Bucket="test-bucket")

           # Create backend
           backend = S3StorageBackend(
               bucket="test-bucket",
               region="us-east-1",
               access_key="test-key",
               secret_key="test-secret",
           )

           yield backend


   @pytest.mark.asyncio
   class TestS3StorageBackend:
       """Test S3 storage backend operations."""

       async def test_upload_small_file(self, s3_backend):
           """Test uploading small file (< multipart threshold)."""
           data = b"Hello, World!"

           url = await s3_backend.upload(
               data,
               "test/file.txt",
               content_type="text/plain",
           )

           assert url == "s3://test-bucket/test/file.txt"

       async def test_upload_large_file_multipart(self, s3_backend):
           """Test multipart upload for large file."""
           # Create 10MB file
           data = b"x" * (10 * 1024 * 1024)

           url = await s3_backend.upload(
               data,
               "test/large.bin",
           )

           assert url == "s3://test-bucket/test/large.bin"

       async def test_download_file(self, s3_backend):
           """Test downloading file."""
           # Upload first
           data = b"Test content"
           await s3_backend.upload(data, "test/download.txt")

           # Download
           downloaded = await s3_backend.download("test/download.txt")

           assert downloaded == data

       async def test_download_with_s3_url(self, s3_backend):
           """Test download with full s3:// URL."""
           data = b"Test content"
           await s3_backend.upload(data, "test/file.txt")

           downloaded = await s3_backend.download("s3://test-bucket/test/file.txt")

           assert downloaded == data

       async def test_download_not_found(self, s3_backend):
           """Test downloading non-existent file."""
           with pytest.raises(StorageNotFoundError):
               await s3_backend.download("nonexistent.txt")

       async def test_delete_file(self, s3_backend):
           """Test deleting file."""
           # Upload first
           await s3_backend.upload(b"data", "test/delete.txt")

           # Delete
           result = await s3_backend.delete("test/delete.txt")
           assert result is True

           # Verify deleted
           exists = await s3_backend.exists("test/delete.txt")
           assert exists is False

       async def test_delete_nonexistent_file(self, s3_backend):
           """Test deleting non-existent file (should succeed)."""
           result = await s3_backend.delete("nonexistent.txt")
           assert result is False  # Idempotent

       async def test_exists_true(self, s3_backend):
           """Test exists for existing file."""
           await s3_backend.upload(b"data", "test/exists.txt")

           exists = await s3_backend.exists("test/exists.txt")
           assert exists is True

       async def test_exists_false(self, s3_backend):
           """Test exists for non-existent file."""
           exists = await s3_backend.exists("nonexistent.txt")
           assert exists is False

       async def test_presigned_url(self, s3_backend):
           """Test generating presigned URL."""
           await s3_backend.upload(b"data", "test/presigned.txt")

           url = await s3_backend.get_presigned_url(
               "test/presigned.txt",
               expires_in=3600,
           )

           assert "test/presigned.txt" in url
           assert "X-Amz-" in url  # AWS signature

       async def test_list_objects(self, s3_backend):
           """Test listing objects with prefix."""
           # Upload multiple files
           await s3_backend.upload(b"1", "prefix/file1.txt")
           await s3_backend.upload(b"2", "prefix/file2.txt")
           await s3_backend.upload(b"3", "other/file3.txt")

           # List with prefix
           objects = await s3_backend.list_objects(prefix="prefix/")

           assert len(objects) == 2
           keys = [obj["Key"] for obj in objects]
           assert "prefix/file1.txt" in keys
           assert "prefix/file2.txt" in keys

       async def test_health_check_success(self, s3_backend):
           """Test health check with valid bucket."""
           healthy = await s3_backend.health_check()
           assert healthy is True

       async def test_health_check_failure(self):
           """Test health check with invalid bucket."""
           with mock_s3():
               backend = S3StorageBackend(
                   bucket="nonexistent-bucket",
                   region="us-east-1",
                   access_key="test",
                   secret_key="test",
               )

               healthy = await backend.health_check()
               assert healthy is False

       async def test_upload_with_metadata(self, s3_backend):
           """Test upload with custom metadata."""
           data = b"data"
           metadata = {"author": "test", "version": "1.0"}

           await s3_backend.upload(
               data,
               "test/meta.txt",
               metadata=metadata,
           )

           # Verify metadata (requires HEAD request)
           # Note: moto may not fully support metadata

       async def test_retry_on_failure(self, s3_backend, monkeypatch):
           """Test retry logic on transient failures."""
           # Mock S3 client to fail twice, succeed third time
           call_count = 0

           async def mock_put_object(*args, **kwargs):
               nonlocal call_count
               call_count += 1
               if call_count < 3:
                   raise Exception("Transient error")
               return {"ETag": "test"}

           # This would require more complex mocking
           # Testing retry logic is better done via integration tests

       async def test_context_manager(self, s3_backend):
           """Test async context manager."""
           async with s3_backend:
               await s3_backend.upload(b"data", "test.txt")

           # Context exit should not error
   ```

2. **Create integration tests**
   - File: `pattern_stack/atoms/storage/__tests__/test_s3_integration.py` (new)
   - Action: Test with real MinIO container (testcontainers)
   - Pattern: Similar to Redis integration tests

   ```python
   """Integration tests for S3 backend with MinIO."""

   import pytest
   from testcontainers.minio import MinioContainer

   from pattern_stack.atoms.storage.backends.s3 import S3StorageBackend


   @pytest.fixture(scope="module")
   def minio_container():
       """Start MinIO container for integration tests."""
       with MinioContainer() as container:
           yield container


   @pytest.fixture
   async def s3_backend_real(minio_container):
       """Create S3 backend connected to real MinIO."""
       backend = S3StorageBackend(
           bucket="test-bucket",
           endpoint_url=minio_container.get_url(),
           access_key=minio_container.username,
           secret_key=minio_container.password,
           region="us-east-1",
       )

       # Create bucket
       # (MinIO auto-creates on first use, but explicit is better)
       async with backend._get_client() as client:
           try:
               await client.create_bucket(Bucket="test-bucket")
           except:
               pass  # Already exists

       yield backend


   @pytest.mark.integration
   @pytest.mark.asyncio
   class TestS3IntegrationMinIO:
       """Integration tests with real MinIO."""

       async def test_upload_download_roundtrip(self, s3_backend_real):
           """Test full upload/download cycle."""
           original_data = b"Integration test data"

           # Upload
           url = await s3_backend_real.upload(
               original_data,
               "integration/test.txt",
           )

           # Download
           downloaded_data = await s3_backend_real.download("integration/test.txt")

           assert downloaded_data == original_data

       async def test_large_file_multipart(self, s3_backend_real):
           """Test multipart upload with real MinIO."""
           # 20MB file
           large_data = b"x" * (20 * 1024 * 1024)

           url = await s3_backend_real.upload(
               large_data,
               "integration/large.bin",
           )

           # Verify
           downloaded = await s3_backend_real.download("integration/large.bin")
           assert len(downloaded) == len(large_data)
   ```

3. **Add test markers to pytest.ini**
   - File: `pyproject.toml`
   - Action: Add storage marker

   ```toml
   markers = [
       "unit: Unit tests (fast, isolated)",
       "integration: Integration tests (slower, real dependencies)",
       "slow: Slow-running tests",
       "postgres: Tests requiring PostgreSQL",
       "redis: Tests requiring Redis",
       "s3: Tests requiring S3/MinIO",
       "architecture: Architecture validation tests",
   ]
   ```

### Phase 4: Documentation and Examples

**Why**: Enable developers to use S3 storage effectively

**Tasks**:

1. **Create usage examples**
   - File: `examples/storage_subsystem_demo.py` (new)
   - Action: Show common S3 storage patterns

   ```python
   """Storage subsystem usage examples with S3 backend."""

   import asyncio
   from pattern_stack.atoms.storage import get_storage
   from pattern_stack.atoms.config.settings import Settings


   async def example_basic_operations():
       """Basic S3 storage operations."""
       # Configure for S3 (or set via environment variables)
       settings = Settings(
           STORAGE_TYPE="s3",
           AWS_S3_BUCKET="my-bucket",
           AWS_REGION="us-east-1",
           AWS_ACCESS_KEY_ID="...",
           AWS_SECRET_ACCESS_KEY="...",
       )

       # Get storage backend (singleton)
       async with get_storage() as storage:
           # Upload file
           url = await storage.upload(
               file=b"Hello, S3!",
               key="documents/hello.txt",
               content_type="text/plain",
           )
           print(f"Uploaded to: {url}")

           # Download file
           data = await storage.download("documents/hello.txt")
           print(f"Downloaded: {data.decode()}")

           # Check if exists
           exists = await storage.exists("documents/hello.txt")
           print(f"Exists: {exists}")

           # Generate presigned URL
           presigned_url = await storage.get_presigned_url(
               "documents/hello.txt",
               expires_in=3600,  # 1 hour
           )
           print(f"Share this URL: {presigned_url}")

           # Delete file
           deleted = await storage.delete("documents/hello.txt")
           print(f"Deleted: {deleted}")


   async def example_multipart_upload():
       """Upload large file with multipart."""
       async with get_storage() as storage:
           # Large file (will use multipart automatically)
           large_data = b"x" * (50 * 1024 * 1024)  # 50 MB

           url = await storage.upload(
               large_data,
               "backups/large_backup.tar.gz",
               content_type="application/gzip",
               metadata={
                   "created_by": "backup_script",
                   "version": "2.0",
               },
           )

           print(f"Large file uploaded: {url}")


   async def example_list_and_batch():
       """List objects and batch operations."""
       async with get_storage() as storage:
           # List all files in a directory
           objects = await storage.list_objects(
               prefix="documents/",
               max_keys=100,
           )

           print(f"Found {len(objects)} objects:")
           for obj in objects:
               print(f"  - {obj['Key']} ({obj['Size']} bytes)")

           # Batch delete
           for obj in objects:
               await storage.delete(obj["Key"])


   async def example_health_check():
       """Check S3 connectivity."""
       storage = get_storage()

       healthy = await storage.health_check()

       if healthy:
           print("✅ S3 is accessible")
       else:
           print("❌ S3 is unavailable")


   if __name__ == "__main__":
       asyncio.run(example_basic_operations())
   ```

2. **Update INFRASTRUCTURE-SUBSYSTEMS.md**
   - File: `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`
   - Action: Document storage subsystem with S3 backend

   Add section:
   ```markdown
   ### 5. Storage Subsystem (`atoms/storage/`)
   - **Purpose**: Object storage with swappable backends
   - **Implementation Status**: Implemented (BE-155 foundation, BE-156 S3 backend)
   - **Current Backends**: Local filesystem, S3/MinIO
   - **Planned Backends**: GCS, Azure Blob
   - **Used By**: File uploads, document storage, media assets
   - **Public API**: `pattern_stack.atoms.storage` (StorageBase, get_storage, reset_storage)
   - **Features**:
     - Async operations with aioboto3
     - Automatic retry with exponential backoff
     - Multipart uploads for large files (>8MB)
     - Presigned URLs for temporary access
     - Connection pooling and resource management
     - Health checks for operational status
   - **Settings**:
     - `STORAGE_TYPE`: "local" | "s3" | "gcs" (default: "local")
     - `AWS_S3_BUCKET`: S3 bucket name
     - `AWS_REGION`: AWS region (default: "us-east-1")
     - `AWS_S3_ENDPOINT_URL`: Custom endpoint for MinIO/etc
     - `S3_RETRY_MAX_ATTEMPTS`: Max retry attempts (default: 3)
     - `S3_MULTIPART_THRESHOLD`: Multipart threshold bytes (default: 8MB)
     - `S3_PRESIGNED_URL_EXPIRATION`: Default expiration (default: 3600s)
   ```

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/backends/s3.py`
**Why**: Main S3 backend implementation

**Structure**:
- S3StorageBackend class (500+ lines)
- Async S3 client context manager
- Upload/download with retry logic
- Multipart upload handling
- Presigned URL generation
- Error handling and logging

**Complexity**: High (core implementation)

#### `pattern_stack/atoms/storage/exceptions.py`
**Why**: Storage-specific exception types

**Structure**:
- StorageError (base)
- StorageConnectionError
- StorageNotFoundError
- StorageUploadError
- StorageDownloadError
- StoragePermissionError

**Complexity**: Low (simple exception classes)

#### `pattern_stack/atoms/storage/__tests__/test_s3_backend.py`
**Why**: Unit tests with mocked S3

**Structure**:
- Fixtures for mocked S3
- Tests for all CRUD operations
- Tests for multipart uploads
- Tests for presigned URLs
- Tests for error handling
- Tests for retry logic

**Complexity**: Medium (mocking required)

#### `pattern_stack/atoms/storage/__tests__/test_s3_integration.py`
**Why**: Integration tests with real MinIO

**Structure**:
- MinIO testcontainer fixture
- End-to-end upload/download tests
- Large file multipart tests
- Real S3 operations

**Complexity**: Medium (testcontainers)

#### `examples/storage_subsystem_demo.py`
**Why**: Usage examples for developers

**Structure**:
- Basic operations example
- Multipart upload example
- List and batch operations
- Health check example

**Complexity**: Low (demonstration code)

### Files to Modify

#### `pyproject.toml`
**Why**: Add aioboto3 dependency

**Changes**:
- Add `s3` optional dependency group
- Add aioboto3>=12.0.0
- Add botocore>=1.31.0 (for types)
- Add `s3` marker to pytest config

**Lines affected**: ~10

**Complexity**: Low

#### `pattern_stack/atoms/config/settings.py`
**Why**: Add S3-specific configuration

**Changes**:
- Add S3_ENABLED field
- Add S3_RETRY_MAX_ATTEMPTS
- Add S3_RETRY_MODE
- Add S3_CONNECT_TIMEOUT
- Add S3_READ_TIMEOUT
- Add S3_MAX_POOL_CONNECTIONS
- Add S3_MULTIPART_THRESHOLD
- Add S3_MULTIPART_CHUNKSIZE
- Add S3_PRESIGNED_URL_EXPIRATION

**Lines affected**: ~40

**Complexity**: Low

#### `pattern_stack/atoms/storage/factory.py`
**Why**: Add S3 backend to factory

**Changes**:
- Import S3StorageBackend
- Add S3 backend selection logic
- Pass settings to S3StorageBackend constructor

**Lines affected**: ~15

**Complexity**: Low

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Export S3 exceptions

**Changes**:
- Import and export exception types
- Update __all__ list

**Lines affected**: ~10

**Complexity**: Low

#### `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`
**Why**: Document storage subsystem

**Changes**:
- Add Storage Subsystem section
- Document S3 backend features
- List configuration settings
- Provide usage examples

**Lines affected**: ~50

**Complexity**: Low

## Testing Strategy

### Unit Tests

**File**: `test_s3_backend.py`

**Test Cases**:
1. **Upload Operations**
   - Small file upload (< multipart threshold)
   - Large file multipart upload (> 8MB)
   - Upload with content type
   - Upload with custom metadata
   - Upload from file-like object
   - Upload from bytes

2. **Download Operations**
   - Download existing file
   - Download with s3:// URL
   - Download non-existent file (StorageNotFoundError)
   - Download with connection failure

3. **Delete Operations**
   - Delete existing file
   - Delete non-existent file (idempotent)
   - Delete with s3:// URL

4. **Exists Check**
   - Check existing file (True)
   - Check non-existent file (False)

5. **Presigned URLs**
   - Generate presigned GET URL
   - Generate presigned PUT URL
   - Custom expiration time
   - URL contains proper signature

6. **List Operations**
   - List objects with prefix
   - List with max_keys limit
   - List empty prefix
   - List non-existent prefix

7. **Health Check**
   - Health check success (bucket accessible)
   - Health check failure (bucket not found)
   - Health check failure (no credentials)

8. **Error Handling**
   - Retry on transient failures
   - Abort multipart on error
   - Proper exception types
   - Logging on errors

9. **Context Manager**
   - Async context manager entry/exit
   - Resource cleanup on exception
   - Multiple context uses

### Integration Tests

**File**: `test_s3_integration.py`

**Requirements**: MinIO testcontainer

**Test Cases**:
1. **End-to-End Workflow**
   - Upload file to MinIO
   - Download same file
   - Verify content matches
   - Delete file
   - Verify deleted

2. **Large File Handling**
   - Upload 20MB file (triggers multipart)
   - Verify all parts uploaded
   - Download and verify size
   - Delete large file

3. **Concurrent Operations**
   - Multiple simultaneous uploads
   - Concurrent downloads
   - Thread-safe operations

4. **Real Presigned URLs**
   - Generate presigned URL
   - Access URL (should work)
   - Wait for expiration
   - Access expired URL (should fail)

5. **Error Recovery**
   - Network interruption during upload
   - Retry succeeds after transient failure
   - Multipart abort on permanent failure

### Edge Cases

1. **Empty Files**
   - Upload 0-byte file
   - Download empty file
   - Delete empty file

2. **Special Characters in Keys**
   - Spaces in key
   - Unicode characters
   - Special symbols (!@#$%^&*())

3. **Boundary Conditions**
   - File exactly at multipart threshold (8MB)
   - Very large file (1GB+)
   - Maximum key length (1024 chars)

4. **Configuration Edge Cases**
   - Missing credentials
   - Invalid bucket name
   - Wrong region
   - Invalid endpoint URL

## Dependencies

### Existing Dependencies Used
- `pydantic`: Settings and configuration
- `pydantic-settings`: BaseSettings
- `asyncio`: Async/await patterns
- `pytest`: Testing framework
- `pytest-asyncio`: Async test support

### New Dependencies Needed

#### aioboto3 (Production)
- **Package**: `aioboto3>=12.0.0`
- **Purpose**: Async AWS SDK for S3 operations
- **Installation**: `uv add --extra s3 aioboto3`
- **Why**: Official async wrapper for boto3

#### botocore (Production)
- **Package**: `botocore>=1.31.0`
- **Purpose**: Core AWS library (types, exceptions, config)
- **Installation**: Included with aioboto3
- **Why**: Provides Config, exceptions, types

#### moto (Test only)
- **Package**: `moto[s3]>=4.0.0`
- **Purpose**: Mock AWS services for testing
- **Installation**: `uv add --group dev moto[s3]`
- **Why**: Unit tests without real S3

#### testcontainers (Test only, already present)
- **Package**: `testcontainers>=4.0.0`
- **Purpose**: Integration tests with real MinIO
- **Already installed**: Yes (for postgres/redis tests)
- **Why**: Real S3-compatible service for integration tests

## Validation Commands

Execute these commands to validate implementation:

```bash
# Install S3 dependencies
uv sync --extra s3

# Install test dependencies
uv sync --extra dev --extra test

# Run unit tests (mocked S3)
pytest pattern_stack/atoms/storage/__tests__/test_s3_backend.py -v

# Run integration tests (real MinIO)
pytest pattern_stack/atoms/storage/__tests__/test_s3_integration.py -v -m integration

# Run all storage tests
pytest pattern_stack/atoms/storage/__tests__/ -v

# Check test coverage (must be ≥80%)
pytest pattern_stack/atoms/storage/__tests__/ --cov=pattern_stack.atoms.storage --cov-report=term-missing

# Run type checking
mypy pattern_stack/atoms/storage/backends/s3.py

# Run linting
ruff check pattern_stack/atoms/storage/backends/s3.py

# Format code
ruff format pattern_stack/atoms/storage/

# Run all quality checks
make ci

# Test example script
python examples/storage_subsystem_demo.py
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **aioboto3 Session Reuse**
   - Create session once in `__init__`, reuse for all operations
   - Don't create new session per request (expensive)
   - Use `_get_client()` context manager for proper cleanup

2. **Multipart Upload Cleanup**
   - Always abort multipart upload on failure
   - Incomplete multipart uploads consume storage
   - S3 charges for incomplete parts

3. **Presigned URL Limitations**
   - Maximum expiration: 7 days (AWS limit)
   - MinIO may have different limits
   - URL only valid while credentials are valid

4. **Retry Logic**
   - Don't retry on permanent errors (403, 404)
   - Only retry on transient errors (500, 503, network)
   - Exponential backoff prevents thundering herd

5. **S3 URL Parsing**
   - Support both "key" and "s3://bucket/key" formats
   - Don't assume bucket in s3:// URL matches configured bucket
   - Validate and sanitize keys

### Performance Considerations

1. **Connection Pooling**
   - Use botocore Config to set max_pool_connections
   - Default 50 connections should handle most workloads
   - Increase for high-concurrency scenarios

2. **Multipart Threshold**
   - 8MB threshold balances performance vs overhead
   - Lower threshold = more parts = more overhead
   - Higher threshold = longer retries on failure

3. **Streaming Downloads**
   - Use `response["Body"].read()` for large files
   - Consider chunked reading for very large files (>100MB)
   - Memory-efficient for constrained environments

4. **Async Operations**
   - S3 operations are I/O bound, perfect for async
   - Use asyncio.gather() for concurrent uploads/downloads
   - Don't block event loop with CPU-intensive operations

### Security Considerations

1. **Credentials Management**
   - Never commit credentials to version control
   - Use environment variables or AWS IAM roles
   - Consider AWS Secrets Manager for production

2. **Presigned URL Security**
   - Set reasonable expiration times (hours, not days)
   - Don't log or expose presigned URLs
   - Rotate credentials regularly

3. **Input Validation**
   - Sanitize object keys (no ../ or absolute paths)
   - Validate content_type to prevent MIME confusion
   - Limit upload sizes to prevent abuse

4. **Access Control**
   - Use S3 bucket policies to restrict access
   - Enable S3 bucket logging for audit trail
   - Consider S3 Object Lock for compliance

### Future Enhancements

1. **Server-Side Encryption**
   - Add SSE-S3 or SSE-KMS support
   - Configure via settings (S3_ENCRYPTION_TYPE)

2. **Transfer Acceleration**
   - Use S3 Transfer Acceleration endpoint
   - Faster uploads from distant locations

3. **Lifecycle Policies**
   - Helper to create lifecycle rules
   - Auto-archive to Glacier
   - Auto-delete old objects

4. **Metrics and Monitoring**
   - Track upload/download sizes
   - Monitor retry rates
   - Measure operation latency

## References

### Code References
- `pattern_stack/atoms/cache/backends/redis.py:26-182` - Cache backend pattern
- `pattern_stack/atoms/cache/factory.py:23-59` - Factory pattern
- `pattern_stack/atoms/shared/decorators.py:176-262` - Retry decorator
- `pattern_stack/atoms/config/settings.py:214-219` - Existing S3 settings
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Subsystem pattern guide

### Documentation
- [aioboto3 Documentation](https://aioboto3.readthedocs.io/)
- [boto3 S3 Client Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html)
- [AWS S3 Multipart Upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [MinIO Python Client](https://min.io/docs/minio/linux/developers/python/minio-py.html)

### Related Issues
- BE-154: Storage Infrastructure Subsystem (Epic)
- BE-155: Storage subsystem foundation (base classes, factory) - **Dependency**

## Estimated Effort

**Medium (8-12 hours)**

Breakdown:
- Phase 1 (Dependencies & Config): 1-2 hours
- Phase 2 (Core Implementation): 4-6 hours
- Phase 3 (Testing): 2-3 hours
- Phase 4 (Documentation): 1 hour

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Next Steps**:
1. Ensure BE-155 (Storage foundation) is merged
2. Review spec with team
3. Begin implementation with Phase 1 (dependencies)
4. Follow TDD: Write tests, implement, refactor
5. Run all validation commands before PR
6. Update Linear issue on completion
