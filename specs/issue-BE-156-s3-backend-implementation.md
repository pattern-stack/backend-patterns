# Task: S3 Backend Implementation

## Metadata
- **Issue**: `BE-156`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T21:22:00Z
- **Session**: `2025-11-15_generate-spec_be-156_a33f79`

## Issue Context

### Problem Statement
The storage infrastructure subsystem (BE-154) requires a production-ready S3 backend implementation to enable file storage capabilities for Pattern Stack applications. This backend must support both AWS S3 (production) and MinIO (local development/testing) using async operations with proper error handling and retry logic.

### Solution Approach
Implement `S3Storage` class following the infrastructure subsystem pattern established by the cache subsystem (`atoms/cache/`). The implementation will:
- Extend `StorageBase` ABC defined in BE-155
- Use `aioboto3` for async S3 operations
- Provide core file operations: upload, download, delete
- Implement async context manager for connection lifecycle
- Wrap boto3 exceptions into custom `StorageError` hierarchy
- Implement retry logic with exponential backoff for transient failures
- Support MinIO via custom endpoint configuration

### Success Criteria
1. S3Storage class implements all StorageBase abstract methods (upload, download, delete)
2. Upload handles both bytes content and file streams
3. Download returns complete file bytes from S3
4. Delete removes objects successfully
5. Custom exception hierarchy for error handling (6 exception types)
6. Retry logic with 3 attempts and exponential backoff
7. MinIO compatibility via custom endpoint support
8. Unit tests with mocked aioboto3 client achieving 95%+ coverage
9. Type hints pass mypy strict validation
10. Async context manager properly manages aioboto3 session/client lifecycle

### User Impact
- Enables file storage capabilities for Pattern Stack applications
- Supports both cloud (AWS S3) and self-hosted (MinIO) deployments
- Provides reliable file operations with proper error handling and retries
- Lays foundation for advanced storage features (presigned URLs, file listing) in future issues

## Codebase Analysis

### Relevant Patterns

**Infrastructure Subsystem Pattern** (from `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`):
- Directory structure: `atoms/{subsystem}/backends/{implementation}.py`
- ABC-based contracts with @abstractmethod decorators
- Async context manager support for resource cleanup
- Factory pattern with singleton instances (BE-158, out of scope)
- Configuration-driven backend selection (BE-158, out of scope)
- Optional health_check() method for monitoring

**Cache Subsystem Reference** (from `atoms/cache/backends/redis.py`):
- Connection management via async context manager
- Error handling: try/except with logging before re-raising
- Configuration integration via `get_settings()`
- Resource cleanup in `__aexit__`
- Custom health_check() implementation
- Consistent logging using `get_logger(__name__)`

**Exception Pattern** (from `pattern_stack/core/exceptions.py`):
- Base exception inheriting from Exception
- Specific exceptions inheriting from base
- Rich context in exception __init__ with detailed messages
- Standard error handling: catch, log, raise custom exception

### Similar Implementations

**RedisCache Backend** (`atoms/cache/backends/redis.py`):
```python
class RedisCache(CacheBase):
    def __init__(self, url: str | None = None, enable_metrics: bool = False):
        super().__init__()
        settings = get_settings()
        self._url = url or settings.REDIS_URL
        # ... initialize client

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
        logger.debug("RedisCache: Closed connection on context exit")
```

**Key Patterns to Follow**:
1. Store configuration in instance variables prefixed with `_`
2. Lazy initialization of connections (in context manager if needed)
3. Explicit resource cleanup in `__aexit__`
4. Error handling with logging before raising
5. Use `get_settings()` for configuration defaults
6. Type hints with proper imports from `typing` and `TYPE_CHECKING`

### Architectural Constraints

1. **Atoms Layer Only**: Can only import from other atoms (shared, config, etc.)
2. **Async-First**: All I/O operations must be async
3. **Type Safety**: Full type hints, must pass mypy strict mode
4. **No Business Logic**: Pure infrastructure, no domain concepts
5. **Testing Requirements**: 95%+ coverage with unit tests (integration tests in BE-160)
6. **Dependency on BE-155**: Assumes StorageBase, schemas, and config exist

## Implementation Plan

### Phase 1: Exception Hierarchy (Foundation)
**Why**: Exceptions must exist before S3Storage implementation can reference them for error handling.

**Tasks**:
1. Create `pattern_stack/atoms/storage/exceptions.py`
   - Define `StorageError` base exception inheriting from Exception
   - Define 5 specific exception types: BucketNotFoundError, ObjectNotFoundError, UploadError, DownloadError, ConnectionError
   - Each exception should accept message and optional context (bucket, key, etc.)
   - Follow pattern from `pattern_stack/core/exceptions.py`

### Phase 2: S3 Backend Core Implementation
**Why**: Core implementation of S3Storage class with connection management and basic operations.

**Tasks**:
1. Create `pattern_stack/atoms/storage/backends/__init__.py` (empty file for package)
2. Create `pattern_stack/atoms/storage/backends/s3.py`
   - Import StorageBase from `pattern_stack.atoms.storage.base`
   - Import schemas from `pattern_stack.atoms.storage.schemas`
   - Import exceptions from `pattern_stack.atoms.storage.exceptions`
   - Implement S3Storage class structure
   - Implement `__init__` accepting optional endpoint_url, access_key, secret_key
   - Implement async context manager (`__aenter__`, `__aexit__`)
   - Implement helper methods: `_get_client()`, `_validate_bucket()`, `_detect_content_type()`

### Phase 3: Core Operations (Upload, Download, Delete)
**Why**: Implement the three core file operations required by StorageBase.

**Tasks**:
1. Implement `upload()` method
   - Accept file content (bytes), bucket, key, optional metadata
   - Detect content-type from filename
   - Use `put_object()` for bytes content
   - Support file streams via `upload_fileobj()` (if file-like object provided)
   - Wrap boto3 ClientError → UploadError
   - Return UploadResult schema

2. Implement `download()` method
   - Accept bucket and key
   - Use `get_object()` to retrieve object
   - Read bytes from streaming response body
   - Wrap NoSuchKey error → ObjectNotFoundError
   - Wrap other ClientError → DownloadError
   - Return bytes

3. Implement `delete()` method
   - Accept bucket and key
   - Use `delete_object()` to remove object
   - Return True if successful (S3 returns success even if object doesn't exist)
   - Wrap errors → appropriate StorageError types

### Phase 4: Error Handling & Retry Logic
**Why**: Production-ready error handling with retry logic for transient failures.

**Tasks**:
1. Implement `_retry_with_backoff()` helper method
   - Accept async callable and max_retries (default: 3)
   - Implement exponential backoff: 1s, 2s, 4s
   - Log retry attempts with warning level
   - Re-raise exception after max retries exhausted

2. Enhance error handling in all operations
   - Wrap botocore.exceptions.ClientError → custom StorageError types
   - Map S3 error codes: 'NoSuchBucket' → BucketNotFoundError, 'NoSuchKey' → ObjectNotFoundError
   - Wrap botocore.exceptions.BotoCoreError → ConnectionError
   - Log all errors before raising custom exceptions

3. Implement bucket validation
   - `_validate_bucket()` method using `head_bucket()`
   - Called before upload/download/delete operations
   - Raises BucketNotFoundError if bucket doesn't exist

### Phase 5: Testing (TDD Approach)
**Why**: Comprehensive test coverage with mocked aioboto3 to ensure correct behavior.

**Tasks**:
1. Create `pattern_stack/__tests__/atoms/storage/__init__.py`
2. Create `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`
3. Write test fixtures
   - `mock_s3_client` fixture using pytest-mock
   - `mock_aioboto3_session` fixture
   - `s3_storage` fixture returning S3Storage instance with mocked session

4. Write initialization tests
   - Test S3Storage accepts configuration parameters
   - Test default values from settings
   - Test custom endpoint for MinIO

5. Write context manager tests
   - Test `__aenter__` creates S3 client
   - Test `__aexit__` closes S3 client
   - Test cleanup on exception

6. Write upload tests
   - Test upload with bytes content
   - Test upload with file stream (mock file object)
   - Test content-type detection
   - Test upload error handling (bucket not found, auth failure)
   - Test UploadResult schema returned

7. Write download tests
   - Test download returns correct bytes
   - Test ObjectNotFoundError on NoSuchKey
   - Test BucketNotFoundError on NoSuchBucket
   - Test DownloadError on other failures

8. Write delete tests
   - Test delete returns True on success
   - Test delete handles non-existent objects gracefully

9. Write retry logic tests
   - Test retry on transient failures (500, 503 errors)
   - Test exponential backoff timing (use freezegun)
   - Test max retries exhausted raises exception

10. Write bucket validation tests
    - Test `_validate_bucket()` with existing bucket
    - Test BucketNotFoundError on non-existent bucket

## Detailed Task Breakdown

### Task 1: Create Exception Hierarchy

**File**: `pattern_stack/atoms/storage/exceptions.py`

**Action**: Define custom exception hierarchy for storage errors

**Implementation Guidance**:
```python
"""Storage subsystem exceptions."""


class StorageError(Exception):
    """Base exception for all storage errors."""


class BucketNotFoundError(StorageError):
    """Raised when S3 bucket does not exist."""

    def __init__(self, bucket: str, message: str | None = None) -> None:
        self.bucket = bucket
        msg = message or f"Bucket '{bucket}' not found"
        super().__init__(msg)


class ObjectNotFoundError(StorageError):
    """Raised when S3 object does not exist."""

    def __init__(self, bucket: str, key: str, message: str | None = None) -> None:
        self.bucket = bucket
        self.key = key
        msg = message or f"Object '{key}' not found in bucket '{bucket}'"
        super().__init__(msg)


class UploadError(StorageError):
    """Raised when file upload fails."""


class DownloadError(StorageError):
    """Raised when file download fails."""


class ConnectionError(StorageError):
    """Raised when connection to S3 fails."""
```

**Reference**: `pattern_stack/core/exceptions.py` (lines 4-132)

**Tests**: Will be tested indirectly through S3Storage tests

---

### Task 2: Create S3Storage Class Structure

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Implement S3Storage class with connection management

**Implementation Guidance**:
```python
"""S3/MinIO storage backend using aioboto3."""

from __future__ import annotations

import asyncio
import mimetypes
from typing import TYPE_CHECKING, Any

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

    async def __aenter__(self) -> S3Storage:
        """Enter async context manager, creating S3 client."""
        self._client = await self._session.client(
            's3',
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

    # Helper methods will go here
    # Core operations will go here
```

**Reference**: `atoms/cache/backends/redis.py` (lines 26-54, 173-181)

**Tests**: `test_s3_backend.py::test_initialization`, `test_s3_backend.py::test_context_manager`

---

### Task 3: Implement Helper Methods

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Add internal helper methods for bucket validation, content-type detection, and retry logic

**Implementation Guidance**:
```python
    def _detect_content_type(self, filename: str) -> str:
        """Detect content type from filename extension.

        Args:
            filename: File name to detect content type from.

        Returns:
            MIME type string (defaults to 'application/octet-stream').
        """
        content_type, _ = mimetypes.guess_type(filename)
        return content_type or 'application/octet-stream'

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
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code in ('404', 'NoSuchBucket'):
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
                delay = base_delay * (2 ** attempt)
                logger.warning(
                    f"Attempt {attempt + 1}/{max_retries} failed, "
                    f"retrying in {delay}s: {e}"
                )
                await asyncio.sleep(delay)
```

**Reference**: aioboto3 patterns documented in research phase

**Tests**: `test_s3_backend.py::test_retry_logic`, `test_s3_backend.py::test_bucket_validation`

---

### Task 4: Implement Upload Operation

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Implement upload() method with retry logic and error handling

**Implementation Guidance**:
```python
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
            'Bucket': bucket,
            'Key': key,
            'Body': content,
            'ContentType': content_type,
        }

        if metadata:
            upload_params['Metadata'] = metadata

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
```

**Reference**: aioboto3 upload patterns from research

**Tests**: `test_s3_backend.py::test_upload_bytes`, `test_s3_backend.py::test_upload_error_handling`

---

### Task 5: Implement Download Operation

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Implement download() method with error handling

**Implementation Guidance**:
```python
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
                async with response['Body'] as stream:
                    return await stream.read()

            return await self._retry_with_backoff(_download)

        except ClientError as e:
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code in ('NoSuchKey', '404'):
                raise ObjectNotFoundError(bucket, key) from e
            elif error_code in ('NoSuchBucket',):
                raise BucketNotFoundError(bucket) from e
            logger.error(f"Download failed for {bucket}/{key}: {e}")
            raise DownloadError(f"Failed to download from {bucket}/{key}") from e
        except BotoCoreError as e:
            logger.error(f"Connection error during download from {bucket}/{key}: {e}")
            raise ConnectionError(f"Connection error: {e}") from e
```

**Reference**: aioboto3 download patterns from research

**Tests**: `test_s3_backend.py::test_download_success`, `test_s3_backend.py::test_download_not_found`

---

### Task 6: Implement Delete Operation

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Implement delete() method

**Implementation Guidance**:
```python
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
            error_code = e.response.get('Error', {}).get('Code', '')
            if error_code in ('NoSuchBucket',):
                raise BucketNotFoundError(bucket) from e
            logger.error(f"Delete failed for {bucket}/{key}: {e}")
            # Don't raise for delete - S3 delete is idempotent
            return True
        except BotoCoreError as e:
            logger.error(f"Connection error during delete of {bucket}/{key}: {e}")
            raise ConnectionError(f"Connection error: {e}") from e
```

**Reference**: S3 delete_object behavior (idempotent)

**Tests**: `test_s3_backend.py::test_delete_success`, `test_s3_backend.py::test_delete_non_existent`

---

### Task 7: Create Test Suite Structure

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Set up test file with fixtures and initial structure

**Implementation Guidance**:
```python
"""Unit tests for S3 storage backend."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from botocore.exceptions import ClientError

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ObjectNotFoundError,
    UploadError,
)
from pattern_stack.atoms.storage.schemas import UploadResult


@pytest.fixture
def mock_s3_client():
    """Mock S3 client for testing."""
    client = AsyncMock()
    # Default successful responses
    client.head_bucket = AsyncMock()
    client.put_object = AsyncMock()
    client.get_object = AsyncMock()
    client.delete_object = AsyncMock()
    return client


@pytest.fixture
def mock_aioboto3_session(mock_s3_client):
    """Mock aioboto3 Session."""
    session = MagicMock()
    client_context = AsyncMock()
    client_context.__aenter__ = AsyncMock(return_value=mock_s3_client)
    client_context.__aexit__ = AsyncMock()
    session.client.return_value = client_context
    return session


@pytest.fixture
async def s3_storage(mock_aioboto3_session):
    """Create S3Storage instance with mocked session."""
    with patch('pattern_stack.atoms.storage.backends.s3.aioboto3.Session', return_value=mock_aioboto3_session):
        storage = S3Storage(
            endpoint_url="http://localhost:9000",
            access_key="minioadmin",
            secret_key="minioadmin",
        )
        async with storage:
            yield storage


# Tests will be added here
```

**Reference**: `pattern_stack/__tests__/atoms/cache/test_memory_backend.py`

**Tests**: This IS the test file

---

### Task 8: Write Initialization Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Test S3Storage initialization and configuration

**Implementation Guidance**:
```python
@pytest.mark.unit
def test_s3_storage_initialization():
    """Test S3Storage accepts configuration parameters."""
    storage = S3Storage(
        endpoint_url="http://localhost:9000",
        access_key="test-key",
        secret_key="test-secret",
        region="us-west-2",
        use_ssl=False,
    )

    assert storage._endpoint_url == "http://localhost:9000"
    assert storage._access_key == "test-key"
    assert storage._secret_key == "test-secret"
    assert storage._region == "us-west-2"
    assert storage._use_ssl is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_context_manager(mock_aioboto3_session):
    """Test async context manager creates and closes client."""
    with patch('pattern_stack.atoms.storage.backends.s3.aioboto3.Session', return_value=mock_aioboto3_session):
        storage = S3Storage()

        assert storage._client is None

        async with storage:
            assert storage._client is not None
            mock_aioboto3_session.client.assert_called_once()
```

**Reference**: Initialization patterns from RedisCache

**Tests**: These ARE the tests for initialization

---

### Task 9: Write Upload Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Test upload operation with various scenarios

**Implementation Guidance**:
```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_bytes(s3_storage, mock_s3_client):
    """Test upload with bytes content."""
    content = b"test file content"

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test-file.txt",
        content=content,
        filename="test-file.txt",
    )

    # Verify S3 client calls
    mock_s3_client.head_bucket.assert_called_once_with(Bucket="test-bucket")
    mock_s3_client.put_object.assert_called_once()
    call_args = mock_s3_client.put_object.call_args[1]
    assert call_args['Bucket'] == "test-bucket"
    assert call_args['Key'] == "test-file.txt"
    assert call_args['Body'] == content
    assert call_args['ContentType'] == "text/plain"

    # Verify result
    assert isinstance(result, UploadResult)
    assert result.bucket == "test-bucket"
    assert result.key == "test-file.txt"
    assert result.size == len(content)
    assert result.content_type == "text/plain"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_bucket_not_found(s3_storage, mock_s3_client):
    """Test upload raises BucketNotFoundError when bucket doesn't exist."""
    # Mock bucket validation failure
    error_response = {'Error': {'Code': 'NoSuchBucket'}}
    mock_s3_client.head_bucket.side_effect = ClientError(error_response, 'HeadBucket')

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage.upload(
            bucket="non-existent",
            key="test.txt",
            content=b"data",
        )

    assert exc_info.value.bucket == "non-existent"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_with_metadata(s3_storage, mock_s3_client):
    """Test upload includes metadata."""
    metadata = {"author": "test-user", "version": "1.0"}

    await s3_storage.upload(
        bucket="test-bucket",
        key="test.txt",
        content=b"data",
        metadata=metadata,
    )

    call_args = mock_s3_client.put_object.call_args[1]
    assert call_args['Metadata'] == metadata
```

**Reference**: Test patterns from cache subsystem tests

**Tests**: These ARE the tests for upload

---

### Task 10: Write Download Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Test download operation with success and error cases

**Implementation Guidance**:
```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_success(s3_storage, mock_s3_client):
    """Test download returns correct bytes."""
    expected_content = b"downloaded file content"

    # Mock streaming response
    mock_body = AsyncMock()
    mock_body.__aenter__ = AsyncMock(return_value=mock_body)
    mock_body.__aexit__ = AsyncMock()
    mock_body.read = AsyncMock(return_value=expected_content)

    mock_s3_client.get_object.return_value = {'Body': mock_body}

    result = await s3_storage.download(bucket="test-bucket", key="test-file.txt")

    assert result == expected_content
    mock_s3_client.get_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-file.txt",
    )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_object_not_found(s3_storage, mock_s3_client):
    """Test download raises ObjectNotFoundError when object doesn't exist."""
    error_response = {'Error': {'Code': 'NoSuchKey'}}
    mock_s3_client.get_object.side_effect = ClientError(error_response, 'GetObject')

    with pytest.raises(ObjectNotFoundError) as exc_info:
        await s3_storage.download(bucket="test-bucket", key="missing.txt")

    assert exc_info.value.bucket == "test-bucket"
    assert exc_info.value.key == "missing.txt"
```

**Reference**: Download patterns from research

**Tests**: These ARE the tests for download

---

### Task 11: Write Delete Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Test delete operation

**Implementation Guidance**:
```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_success(s3_storage, mock_s3_client):
    """Test delete returns True on success."""
    result = await s3_storage.delete(bucket="test-bucket", key="test-file.txt")

    assert result is True
    mock_s3_client.delete_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-file.txt",
    )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_non_existent_object(s3_storage, mock_s3_client):
    """Test delete handles non-existent objects gracefully."""
    # S3 delete_object returns success even if object doesn't exist
    result = await s3_storage.delete(bucket="test-bucket", key="missing.txt")

    assert result is True
```

**Reference**: S3 delete idempotent behavior

**Tests**: These ARE the tests for delete

---

### Task 12: Write Retry Logic Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Action**: Test retry logic with exponential backoff

**Implementation Guidance**:
```python
@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_on_transient_error(s3_storage, mock_s3_client):
    """Test retry logic on transient failures."""
    content = b"test"

    # First two calls fail, third succeeds
    error_response = {'Error': {'Code': '503'}}
    mock_s3_client.put_object.side_effect = [
        ClientError(error_response, 'PutObject'),
        ClientError(error_response, 'PutObject'),
        None,  # Success on third attempt
    ]

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test.txt",
        content=content,
    )

    # Should have called 3 times (2 retries + 1 success)
    assert mock_s3_client.put_object.call_count == 3
    assert isinstance(result, UploadResult)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_exhausted_raises_error(s3_storage, mock_s3_client):
    """Test retry logic raises error after max retries."""
    error_response = {'Error': {'Code': '503'}}
    mock_s3_client.put_object.side_effect = ClientError(error_response, 'PutObject')

    with pytest.raises(UploadError):
        await s3_storage.upload(
            bucket="test-bucket",
            key="test.txt",
            content=b"data",
        )

    # Should have called 3 times (max retries)
    assert mock_s3_client.put_object.call_count == 3
```

**Reference**: Retry patterns from research

**Tests**: These ARE the tests for retry logic

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/exceptions.py`
**Why**: Custom exception hierarchy for storage errors

**Changes**:
- Create new file with 6 exception classes
- StorageError (base)
- BucketNotFoundError, ObjectNotFoundError, UploadError, DownloadError, ConnectionError

**Lines affected**: ~40 lines

**Complexity**: Low

#### `pattern_stack/atoms/storage/backends/__init__.py`
**Why**: Make backends a proper Python package

**Changes**:
- Empty file for package initialization

**Lines affected**: 0 lines (empty file)

**Complexity**: Low

#### `pattern_stack/atoms/storage/backends/s3.py`
**Why**: Core S3 backend implementation

**Changes**:
- S3Storage class extending StorageBase
- Connection management via async context manager
- upload(), download(), delete() methods
- Helper methods: _validate_bucket(), _detect_content_type(), _retry_with_backoff()
- Error handling with custom exceptions
- Retry logic with exponential backoff

**Lines affected**: ~250 lines

**Complexity**: High

#### `pattern_stack/__tests__/atoms/storage/__init__.py`
**Why**: Make storage tests a proper package

**Changes**:
- Empty file for package initialization

**Lines affected**: 0 lines (empty file)

**Complexity**: Low

#### `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`
**Why**: Comprehensive unit tests for S3Storage

**Changes**:
- Test fixtures (mock_s3_client, mock_aioboto3_session, s3_storage)
- Initialization tests
- Context manager tests
- Upload tests (success, errors, metadata)
- Download tests (success, not found)
- Delete tests (success, non-existent)
- Retry logic tests (transient errors, max retries)
- Bucket validation tests

**Lines affected**: ~300 lines

**Complexity**: Medium

### Files to Reference (from BE-155)

#### `pattern_stack/atoms/storage/base.py`
**Why**: StorageBase ABC to extend

**Context**: Contains abstract methods that S3Storage must implement

#### `pattern_stack/atoms/storage/schemas.py`
**Why**: UploadResult schema to return from upload()

**Context**: Pydantic model for upload operation results

#### `pattern_stack/atoms/storage/config.py`
**Why**: StorageSettings for configuration

**Context**: Configuration fields for S3 connection parameters

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`

**Test Cases**:

1. **Initialization Tests**
   - Setup: Create S3Storage with custom parameters
   - Action: Verify configuration stored correctly
   - Assert: All parameters match expected values

2. **Context Manager Tests**
   - Setup: Create S3Storage with mocked session
   - Action: Enter and exit async context manager
   - Assert: Client created on enter, closed on exit

3. **Upload Success Tests**
   - Setup: Mock S3 client with successful responses
   - Action: Upload bytes content
   - Assert: put_object called correctly, UploadResult returned

4. **Upload Error Tests**
   - Setup: Mock S3 client to raise BucketNotFoundError
   - Action: Attempt upload to non-existent bucket
   - Assert: BucketNotFoundError raised with correct bucket name

5. **Upload with Metadata Tests**
   - Setup: Mock S3 client
   - Action: Upload with metadata dict
   - Assert: Metadata included in put_object call

6. **Download Success Tests**
   - Setup: Mock S3 client with streaming response body
   - Action: Download object
   - Assert: Correct bytes returned from stream

7. **Download Not Found Tests**
   - Setup: Mock S3 client to raise NoSuchKey error
   - Action: Attempt download of non-existent object
   - Assert: ObjectNotFoundError raised

8. **Delete Success Tests**
   - Setup: Mock S3 client
   - Action: Delete object
   - Assert: delete_object called, True returned

9. **Delete Non-Existent Tests**
   - Setup: Mock S3 client (delete is idempotent)
   - Action: Delete non-existent object
   - Assert: True returned (no error)

10. **Retry Transient Error Tests**
    - Setup: Mock S3 client to fail twice then succeed
    - Action: Perform upload operation
    - Assert: Operation called 3 times, succeeds on third attempt

11. **Retry Exhausted Tests**
    - Setup: Mock S3 client to always fail
    - Action: Perform upload operation
    - Assert: UploadError raised after 3 attempts

12. **Bucket Validation Tests**
    - Setup: Mock head_bucket response
    - Action: Call _validate_bucket()
    - Assert: BucketNotFoundError raised if bucket doesn't exist

### Edge Cases

1. **Empty File Upload**
   - Scenario: Upload empty bytes content (b"")
   - Expected: UploadResult with size=0
   - Test: Verify S3 accepts empty content

2. **Large File Handling**
   - Scenario: Upload very large bytes content (1MB+)
   - Expected: Upload succeeds without memory issues
   - Test: Mock large content, verify put_object called correctly

3. **Special Characters in Keys**
   - Scenario: Upload with key containing spaces, unicode
   - Expected: Key properly encoded and stored
   - Test: Verify S3 client receives correct key

4. **Content-Type Detection Edge Cases**
   - Scenario: Filename without extension
   - Expected: Defaults to 'application/octet-stream'
   - Test: Verify fallback content type

5. **Connection Timeout**
   - Scenario: S3 client raises BotoCoreError on timeout
   - Expected: ConnectionError raised
   - Test: Mock timeout exception, verify wrapped correctly

## Dependencies

### Existing Dependencies (from BE-155)
- `aioboto3>=13.0.0` (already in project.dependencies from BE-155)
- `types-aioboto3[s3]>=13.0.0` (already in dev dependencies from BE-155)

### Standard Library
- `asyncio` - async/await and sleep for retry backoff
- `mimetypes` - content-type detection from filenames
- `typing` - type hints (TYPE_CHECKING, Any, etc.)

### Pattern Stack Internal
- `pattern_stack.atoms.storage.base` - StorageBase ABC
- `pattern_stack.atoms.storage.schemas` - UploadResult, FileMetadata
- `pattern_stack.atoms.storage.config` - StorageSettings
- `pattern_stack.atoms.config.settings` - get_settings()
- `pattern_stack.atoms.shared.logging` - get_logger()

### Testing Dependencies (already available)
- `pytest>=8.4.1` - test framework
- `pytest-asyncio>=1.1.0` - async test support
- `pytest-mock>=3.11.0` - mocking support
- `freezegun>=1.5.5` - time mocking for retry tests

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run unit tests for S3 backend
pytest pattern_stack/__tests__/atoms/storage/test_s3_backend.py -v

# Run with coverage (target: 95%+)
pytest pattern_stack/__tests__/atoms/storage/test_s3_backend.py --cov=pattern_stack.atoms.storage.backends.s3 --cov-report=term-missing

# Run all storage subsystem tests
pytest pattern_stack/__tests__/atoms/storage/ -v

# Type checking (must pass with zero errors)
mypy pattern_stack/atoms/storage/backends/s3.py

# Linting (must pass with zero errors)
ruff check pattern_stack/atoms/storage/backends/s3.py

# Full CI suite (lint + type-check + test)
make test-unit

# Architecture validation (ensure atoms layer compliance)
make validate
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **aioboto3 Context Manager Nesting**
   - aioboto3 Session.client() returns a context manager
   - Must call `__aenter__` and `__aexit__` on the client context manager
   - Store the entered client, not the context manager itself

2. **S3 Error Code Variations**
   - NoSuchBucket can be error code 'NoSuchBucket' or '404'
   - NoSuchKey can be error code 'NoSuchKey' or '404'
   - Always check both variants in error handling

3. **Delete Operation Idempotency**
   - S3 delete_object returns success even if object doesn't exist
   - Don't treat non-existent object as error for delete
   - Always return True unless connection error

4. **Streaming Response Body**
   - download() must read from response['Body'] async context manager
   - Body is an async stream, must use `async with` and `await read()`
   - Don't forget to properly close the stream

5. **Content-Type Detection**
   - mimetypes.guess_type() can return None
   - Always provide fallback: 'application/octet-stream'
   - Use filename parameter if provided, else key

6. **Retry Logic Scope**
   - Only retry on ClientError and BotoCoreError
   - Don't retry on custom exceptions (BucketNotFoundError, etc.)
   - Wrap retry logic around boto3 operations, not entire methods

7. **Mock Testing Complexity**
   - aioboto3 requires nested mocking: Session → client() → __aenter__
   - Use patch('aioboto3.Session') to replace at import time
   - Mock both __aenter__ and __aexit__ for context manager

### Performance Considerations

1. **Retry Backoff Delays**
   - Exponential backoff: 1s, 2s, 4s (total 7s max for 3 retries)
   - Configurable base_delay parameter for testing
   - Use asyncio.sleep for non-blocking delays

2. **Large File Handling**
   - Current implementation uses put_object for bytes
   - For very large files (>5GB), consider multipart upload (future enhancement)
   - Stream reading for download prevents loading entire file in memory at once

3. **Connection Pooling**
   - aioboto3 uses connection pooling internally
   - Single client instance reused across operations within context
   - Close client in __aexit__ to release connections

### Security Considerations

1. **Credentials Management**
   - Never log access_key or secret_key
   - Use environment variables via StorageSettings
   - Support IAM roles for production (credentials can be None)

2. **SSL/TLS**
   - Default use_ssl=True for production
   - Allow use_ssl=False for local MinIO development
   - Validate SSL certificates in production

3. **Bucket Validation**
   - Always validate bucket exists before operations
   - Prevents confusing error messages
   - head_bucket requires ListBucket permission

### Future Enhancements

1. **Multipart Upload** (Phase 2)
   - For files >5GB
   - Better performance for large uploads
   - Resumable uploads

2. **Presigned URLs** (BE-157)
   - generate_presigned_url() for temporary access
   - Configurable expiration time
   - Separate issue

3. **List Files** (BE-157)
   - list_objects_v2() for listing bucket contents
   - Pagination support
   - Prefix filtering

4. **Server-Side Encryption**
   - SSE-S3, SSE-KMS support
   - Configurable via StorageSettings
   - Add ServerSideEncryption parameter to put_object

5. **Progress Callbacks**
   - Upload/download progress tracking
   - Useful for large files
   - Callback parameter to upload/download methods

## References

### Code References

- `pattern_stack/atoms/cache/backends/redis.py:26-181` - RedisCache backend structure
- `pattern_stack/atoms/cache/base.py:19-101` - CacheBase ABC pattern
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Infrastructure subsystem pattern
- `pattern_stack/core/exceptions.py:4-132` - Exception pattern
- `pattern_stack/__tests__/atoms/cache/test_memory_backend.py` - Testing patterns

### Documentation

- `CLAUDE.md#architecture` - Atomic Architecture overview
- `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Infrastructure subsystem pattern
- `pyproject.toml` - Project configuration and dependencies
- Linear Issue BE-154 - Parent epic context
- Linear Issue BE-155 - Foundation (base, schemas, config)

### External Documentation

- [aioboto3 Documentation](https://aioboto3.readthedocs.io/) - Async boto3 library
- [boto3 S3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html) - S3 client API
- [MinIO Python Guide](https://min.io/docs/minio/linux/developers/python/minio-py.html) - MinIO compatibility

## Estimated Effort

**Medium** - 4-6 hours implementation + 2-3 hours testing

**Breakdown**:
- Exception hierarchy: 30 minutes
- S3Storage class structure: 1 hour
- Core operations (upload, download, delete): 2 hours
- Error handling & retry logic: 1 hour
- Helper methods: 30 minutes
- Test fixtures and setup: 1 hour
- Test cases (12+ tests): 2 hours
- Debugging and refinement: 1 hour

**Total**: 6-9 hours

## Ready for Implementation

This spec is complete and ready for TDD implementation workflow.

### Implementation Order (TDD)

1. Write test for StorageError hierarchy → Implement exceptions.py
2. Write test for S3Storage.__init__ → Implement constructor
3. Write test for context manager → Implement __aenter__/__aexit__
4. Write test for _detect_content_type → Implement helper
5. Write test for _validate_bucket → Implement helper
6. Write test for upload (mocked) → Implement upload()
7. Write test for download (mocked) → Implement download()
8. Write test for delete (mocked) → Implement delete()
9. Write test for retry logic → Implement _retry_with_backoff()
10. Write test for error scenarios → Enhance error handling
11. Run full test suite with coverage → Verify 95%+ coverage
12. Run mypy and ruff → Fix type/lint issues

### Success Checklist

- [ ] All 12+ unit tests passing
- [ ] Coverage ≥95% on pattern_stack.atoms.storage.backends.s3
- [ ] mypy --strict passes with zero errors
- [ ] ruff check passes with zero errors
- [ ] All abstract methods from StorageBase implemented
- [ ] Context manager properly manages aioboto3 client lifecycle
- [ ] Error handling converts all boto3 exceptions to StorageError types
- [ ] Retry logic works with exponential backoff
- [ ] MinIO compatibility verified via endpoint_url parameter
- [ ] No business logic (pure infrastructure layer)
- [ ] Follows infrastructure subsystem pattern from cache subsystem
