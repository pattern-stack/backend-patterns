# Task: Storage Subsystem Enhancements - Extended Operations & Observability

## Metadata
- **Issue**: `BE-161`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T21:45:00Z
- **Parent Epic**: BE-154 (Storage Infrastructure Subsystem)
- **Depends On**: BE-156 (S3 Backend Implementation)

## Issue Context

### Problem Statement
The initial S3 backend implementation (BE-156) provides core upload/download/delete operations but lacks several important features identified in the PR review:

1. **Missing Operations**: No methods for listing objects, checking existence, retrieving metadata, or copying objects
2. **Limited Observability**: No metrics, performance tracking, or monitoring capabilities
3. **URL Generation Issues**: Current URL construction doesn't support virtual-hosted-style URLs required by AWS S3
4. **Exception Naming Conflict**: Custom `ConnectionError` shadows Python's built-in exception
5. **Unused Schema**: `FileMetadata` schema defined but not utilized in any operations
6. **No Connection Validation**: No way to test S3 connectivity on startup

### Solution Approach
Extend the S3 backend implementation with enhanced operations, observability, and production-ready features while maintaining backward compatibility and following the infrastructure subsystem pattern.

### Success Criteria
1. Add `list_objects()` method returning `FileMetadata` objects with pagination support
2. Add `exists()` method for checking object existence without downloading
3. Add `get_metadata()` method for retrieving metadata without downloading content
4. Add `copy()` method for server-side object copying
5. Add `validate_connection()` method for startup connectivity testing
6. Rename `ConnectionError` to `StorageConnectionError` to avoid shadowing built-in
7. Fix URL generation to support virtual-hosted-style URLs (AWS S3 standard)
8. Add metrics tracking: upload/download sizes, durations, retry counts
9. Add configuration validation for MinIO vs AWS S3 setups
10. Unit tests achieving 95%+ coverage on new functionality
11. Integration tests with MinIO for new operations
12. Documentation updates with migration guide

### User Impact
- **Enhanced File Discovery**: Applications can list and search for stored files
- **Performance Optimization**: Check file existence without downloading, reducing bandwidth
- **Metadata Operations**: Access file metadata efficiently for indexing and cataloging
- **Server-Side Operations**: Fast object copying within S3 without data transfer
- **Production Readiness**: Connection validation and metrics for monitoring
- **AWS S3 Compatibility**: Proper URL generation for production deployments
- **Better Error Messages**: Clear exception naming without shadowing built-ins

## Codebase Analysis

### Relevant Context from PR Review

**Claude's Review Recommendations** (PR #230):

1. **Missing Methods to Add**:
   ```python
   async def list_objects(bucket: str, prefix: str = "", max_keys: int = 1000) -> list[FileMetadata]
   async def exists(bucket: str, key: str) -> bool
   async def get_metadata(bucket: str, key: str) -> FileMetadata
   async def copy(source_bucket: str, source_key: str, dest_bucket: str, dest_key: str) -> UploadResult
   ```

2. **URL Construction Issue** (s3.py:207):
   - Current: `f"{self._endpoint_url or 'https://s3.amazonaws.com'}/{bucket}/{key}"`
   - Problem: AWS S3 prefers virtual-hosted-style: `https://bucket.s3.region.amazonaws.com/key`
   - Path-style URLs being deprecated by AWS

3. **Exception Naming Collision**:
   - Current: `ConnectionError` shadows Python built-in
   - Recommendation: Rename to `StorageConnectionError`

4. **Observability Recommendations**:
   - Track upload/download sizes and durations
   - Count retry attempts per operation
   - Monitor bucket access patterns

### Existing Implementation (from BE-156)

**Current S3Storage Class** (`atoms/storage/backends/s3.py`):
```python
class S3Storage(StorageBase):
    async def upload(...) -> UploadResult
    async def download(...) -> bytes
    async def delete(...) -> bool

    # Helper methods
    def _detect_content_type(...) -> str
    async def _validate_bucket(...) -> None
    async def _retry_with_backoff(...) -> Any
```

**Existing Schemas** (`atoms/storage/schemas.py`):
```python
class UploadResult(BaseModel):
    bucket: str
    key: str
    url: str
    size: int
    content_type: str
    metadata: dict[str, str]

class FileMetadata(BaseModel):  # Currently unused!
    key: str
    size: int
    last_modified: datetime
    content_type: str
    metadata: dict[str, str]
```

### Similar Implementations

**Cache Subsystem Health Check** (`atoms/cache/backends/redis.py`):
```python
async def health_check(self) -> bool:
    """Check if Redis connection is healthy."""
    try:
        await self._client.ping()
        return True
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        return False
```

**Pattern to Follow**: Optional health check method for infrastructure subsystems

### Architectural Constraints

1. **Atoms Layer Only**: Can only import from other atoms
2. **Async-First**: All I/O operations must be async
3. **Type Safety**: Full type hints, must pass mypy strict mode
4. **No Business Logic**: Pure infrastructure, no domain concepts
5. **Backward Compatibility**: Existing methods must not break
6. **Testing Requirements**: 95%+ coverage with unit tests + integration tests
7. **Performance**: Metrics must not significantly impact operation latency

## Implementation Plan

### Phase 1: Exception Refactoring
**Why**: Fix exception naming collision before extending functionality.

**Tasks**:
1. Rename `ConnectionError` → `StorageConnectionError` in exceptions.py
2. Update all imports in s3.py
3. Update all references in tests
4. Add migration note to CHANGELOG

### Phase 2: URL Generation Enhancement
**Why**: Fix AWS S3 compatibility before adding methods that generate URLs.

**Tasks**:
1. Add `_construct_url()` helper method to S3Storage
2. Support both virtual-hosted-style and path-style URLs
3. Auto-detect style based on endpoint_url (MinIO = path, AWS = virtual-hosted)
4. Add configuration option for URL style preference
5. Update upload() to use new URL construction

### Phase 3: Object Existence & Metadata Operations
**Why**: Foundation operations needed by other methods.

**Tasks**:
1. Implement `exists()` method using head_object
   - Return True/False based on object existence
   - Handle NoSuchKey gracefully (return False)
   - Use retry logic for transient errors

2. Implement `get_metadata()` method using head_object
   - Return FileMetadata schema
   - Parse ContentLength, LastModified, ContentType, Metadata
   - Raise ObjectNotFoundError if not exists

### Phase 4: List Objects Operation
**Why**: Critical discovery operation using FileMetadata schema.

**Tasks**:
1. Implement `list_objects()` method using list_objects_v2
   - Accept bucket, prefix (default ""), max_keys (default 1000)
   - Return list[FileMetadata]
   - Handle pagination with continuation tokens
   - Include metadata parsing for each object
   - Use retry logic

### Phase 5: Copy Operation
**Why**: Efficient server-side object copying.

**Tasks**:
1. Implement `copy()` method using copy_object
   - Accept source_bucket, source_key, dest_bucket, dest_key
   - Validate both source and destination buckets
   - Use server-side copy (no data transfer)
   - Return UploadResult for destination object
   - Handle copy-specific errors (source not found, etc.)

### Phase 6: Connection Validation
**Why**: Production-ready startup validation.

**Tasks**:
1. Implement `validate_connection()` method
   - Test S3 connectivity using list_buckets or head_bucket
   - Return bool indicating success/failure
   - Log connection parameters (sanitized, no credentials)
   - Validate credentials are provided for MinIO (custom endpoint)
   - Add configuration validation (region required for AWS, etc.)

### Phase 7: Observability & Metrics
**Why**: Production monitoring and performance tracking.

**Tasks**:
1. Add metrics tracking infrastructure
   - Create `StorageMetrics` dataclass for tracking
   - Add optional `enable_metrics` parameter to S3Storage.__init__
   - Track: operation counts, bytes transferred, durations, retry counts

2. Add metrics collection to operations
   - Wrap operations with timing decorators
   - Track upload/download sizes
   - Increment retry counters
   - Track bucket access patterns (dict[bucket, count])

3. Add metrics exposure
   - Add `get_metrics()` method returning StorageMetrics
   - Add `reset_metrics()` method for testing
   - Log metrics summary periodically (optional)

### Phase 8: Testing
**Why**: Comprehensive test coverage for new functionality.

**Tasks**:
1. Unit Tests (with mocked aioboto3):
   - test_exists_true / test_exists_false
   - test_get_metadata_success / test_get_metadata_not_found
   - test_list_objects_empty / test_list_objects_with_results
   - test_list_objects_pagination
   - test_copy_success / test_copy_source_not_found
   - test_validate_connection_success / test_validate_connection_failure
   - test_url_construction_aws_style / test_url_construction_path_style
   - test_metrics_tracking_upload / test_metrics_tracking_download

2. Integration Tests (with MinIO):
   - test_integration_list_real_files
   - test_integration_exists_real_object
   - test_integration_get_metadata_real_object
   - test_integration_copy_between_buckets
   - test_integration_validate_connection_minio

## Detailed Task Breakdown

### Task 1: Rename ConnectionError to StorageConnectionError

**File**: `pattern_stack/atoms/storage/exceptions.py`

**Action**: Rename exception to avoid shadowing built-in

**Implementation Guidance**:
```python
class StorageConnectionError(StorageError):
    """Raised when connection to S3 fails."""

    def __init__(self, message: str | None = None, endpoint: str | None = None) -> None:
        self.endpoint = endpoint
        msg = message or f"Failed to connect to storage endpoint"
        if endpoint:
            msg += f": {endpoint}"
        super().__init__(msg)
```

**Files to Update**:
- `pattern_stack/atoms/storage/exceptions.py` - Rename class
- `pattern_stack/atoms/storage/backends/s3.py` - Update imports and usage
- `pattern_stack/__tests__/atoms/storage/test_s3_backend.py` - Update test imports

**Tests**: Update existing tests to use new name

---

### Task 2: Implement URL Construction Helper

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Add proper URL generation supporting both styles

**Implementation Guidance**:
```python
def _construct_url(
    self,
    bucket: str,
    key: str,
    style: Literal["virtual-hosted", "path"] | None = None,
) -> str:
    """Construct S3 object URL with proper style.

    Args:
        bucket: Bucket name.
        key: Object key.
        style: URL style override. If None, auto-detects:
               - MinIO (custom endpoint) -> path style
               - AWS S3 (no endpoint) -> virtual-hosted style

    Returns:
        Complete URL to the object.
    """
    # Auto-detect style if not specified
    if style is None:
        style = "path" if self._endpoint_url else "virtual-hosted"

    if style == "virtual-hosted":
        # AWS S3 virtual-hosted-style: https://bucket.s3.region.amazonaws.com/key
        region_part = f".{self._region}" if self._region else ""
        base_url = f"https://{bucket}.s3{region_part}.amazonaws.com"
        return f"{base_url}/{key}"
    else:
        # Path-style (MinIO, legacy): https://endpoint/bucket/key
        base_url = self._endpoint_url or "https://s3.amazonaws.com"
        return f"{base_url}/{bucket}/{key}"
```

**Update**: Modify upload() to use `self._construct_url(bucket, key)`

**Tests**:
- `test_url_construction_virtual_hosted_aws`
- `test_url_construction_path_style_minio`
- `test_url_construction_with_region`

---

### Task 3: Implement exists() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Check object existence without downloading

**Implementation Guidance**:
```python
async def exists(self, bucket: str, key: str) -> bool:
    """Check if object exists in S3.

    Args:
        bucket: Bucket name.
        key: Object key to check.

    Returns:
        True if object exists, False otherwise.

    Raises:
        BucketNotFoundError: If bucket does not exist.
        StorageConnectionError: If connection to S3 fails.
    """
    try:
        async def _check() -> None:
            await self._client.head_object(Bucket=bucket, Key=key)

        await self._retry_with_backoff(_check)
        return True

    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        if error_code in ('NoSuchKey', '404'):
            return False  # Object doesn't exist, not an error
        elif error_code in ('NoSuchBucket',):
            raise BucketNotFoundError(bucket) from e
        logger.error(f"Failed to check existence of {bucket}/{key}: {e}")
        raise StorageError(f"Failed to check object existence") from e
    except BotoCoreError as e:
        logger.error(f"Connection error checking {bucket}/{key}: {e}")
        raise StorageConnectionError(str(e), self._endpoint_url) from e
```

**Tests**:
- `test_exists_returns_true_when_object_exists`
- `test_exists_returns_false_when_object_not_found`
- `test_exists_raises_bucket_not_found`

---

### Task 4: Implement get_metadata() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Retrieve object metadata without downloading content

**Implementation Guidance**:
```python
async def get_metadata(self, bucket: str, key: str) -> FileMetadata:
    """Get object metadata without downloading content.

    Args:
        bucket: Bucket name.
        key: Object key.

    Returns:
        FileMetadata with object information.

    Raises:
        BucketNotFoundError: If bucket does not exist.
        ObjectNotFoundError: If object does not exist.
        StorageConnectionError: If connection to S3 fails.
    """
    try:
        async def _get_head() -> dict:
            return await self._client.head_object(Bucket=bucket, Key=key)

        response = await self._retry_with_backoff(_get_head)

        return FileMetadata(
            key=key,
            size=response['ContentLength'],
            last_modified=response['LastModified'],
            content_type=response.get('ContentType', 'application/octet-stream'),
            metadata=response.get('Metadata', {}),
        )

    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        if error_code in ('NoSuchKey', '404'):
            raise ObjectNotFoundError(bucket, key) from e
        elif error_code in ('NoSuchBucket',):
            raise BucketNotFoundError(bucket) from e
        logger.error(f"Failed to get metadata for {bucket}/{key}: {e}")
        raise DownloadError(f"Failed to get metadata") from e
    except BotoCoreError as e:
        logger.error(f"Connection error getting metadata for {bucket}/{key}: {e}")
        raise StorageConnectionError(str(e), self._endpoint_url) from e
```

**Tests**:
- `test_get_metadata_success`
- `test_get_metadata_not_found`
- `test_get_metadata_parses_fields_correctly`

---

### Task 5: Implement list_objects() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: List objects with prefix filtering and pagination

**Implementation Guidance**:
```python
async def list_objects(
    self,
    bucket: str,
    prefix: str = "",
    max_keys: int = 1000,
) -> list[FileMetadata]:
    """List objects in bucket with optional prefix filtering.

    Args:
        bucket: Bucket name.
        prefix: Optional prefix to filter objects (default: "").
        max_keys: Maximum number of objects to return (default: 1000).

    Returns:
        List of FileMetadata objects.

    Raises:
        BucketNotFoundError: If bucket does not exist.
        StorageConnectionError: If connection to S3 fails.
    """
    try:
        async def _list() -> dict:
            params = {
                'Bucket': bucket,
                'MaxKeys': max_keys,
            }
            if prefix:
                params['Prefix'] = prefix
            return await self._client.list_objects_v2(**params)

        response = await self._retry_with_backoff(_list)

        # Handle empty bucket or no matches
        if 'Contents' not in response:
            return []

        # Parse objects into FileMetadata
        results = []
        for obj in response['Contents']:
            results.append(FileMetadata(
                key=obj['Key'],
                size=obj['Size'],
                last_modified=obj['LastModified'],
                content_type=obj.get('ContentType', 'application/octet-stream'),
                metadata={},  # list_objects_v2 doesn't include user metadata
            ))

        return results

    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        if error_code in ('NoSuchBucket',):
            raise BucketNotFoundError(bucket) from e
        logger.error(f"Failed to list objects in {bucket}: {e}")
        raise StorageError(f"Failed to list objects") from e
    except BotoCoreError as e:
        logger.error(f"Connection error listing objects in {bucket}: {e}")
        raise StorageConnectionError(str(e), self._endpoint_url) from e
```

**Tests**:
- `test_list_objects_empty_bucket`
- `test_list_objects_with_results`
- `test_list_objects_with_prefix_filter`
- `test_list_objects_respects_max_keys`

---

### Task 6: Implement copy() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Server-side object copying

**Implementation Guidance**:
```python
async def copy(
    self,
    source_bucket: str,
    source_key: str,
    dest_bucket: str,
    dest_key: str,
) -> UploadResult:
    """Copy object within S3 using server-side copy.

    Args:
        source_bucket: Source bucket name.
        source_key: Source object key.
        dest_bucket: Destination bucket name.
        dest_key: Destination object key.

    Returns:
        UploadResult for the destination object.

    Raises:
        BucketNotFoundError: If source or destination bucket doesn't exist.
        ObjectNotFoundError: If source object doesn't exist.
        StorageConnectionError: If connection to S3 fails.
    """
    # Validate both buckets exist
    await self._validate_bucket(source_bucket)
    await self._validate_bucket(dest_bucket)

    try:
        copy_source = {'Bucket': source_bucket, 'Key': source_key}

        async def _copy() -> None:
            await self._client.copy_object(
                CopySource=copy_source,
                Bucket=dest_bucket,
                Key=dest_key,
            )

        await self._retry_with_backoff(_copy)

        # Get metadata of copied object
        metadata = await self.get_metadata(dest_bucket, dest_key)

        return UploadResult(
            bucket=dest_bucket,
            key=dest_key,
            url=self._construct_url(dest_bucket, dest_key),
            size=metadata.size,
            content_type=metadata.content_type,
            metadata=metadata.metadata,
        )

    except ObjectNotFoundError:
        # Source object not found during get_metadata
        raise ObjectNotFoundError(source_bucket, source_key)
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        if error_code in ('NoSuchKey', '404'):
            raise ObjectNotFoundError(source_bucket, source_key) from e
        logger.error(f"Failed to copy {source_bucket}/{source_key} to {dest_bucket}/{dest_key}: {e}")
        raise StorageError(f"Failed to copy object") from e
    except BotoCoreError as e:
        logger.error(f"Connection error during copy: {e}")
        raise StorageConnectionError(str(e), self._endpoint_url) from e
```

**Tests**:
- `test_copy_success`
- `test_copy_source_not_found`
- `test_copy_validates_buckets`

---

### Task 7: Implement validate_connection() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Connection and configuration validation

**Implementation Guidance**:
```python
async def validate_connection(self) -> bool:
    """Validate S3 connection and configuration.

    Returns:
        True if connection is valid and accessible.

    Raises:
        StorageConnectionError: If connection validation fails.
    """
    try:
        # Test basic connectivity with list_buckets
        await self._client.list_buckets()

        logger.info(
            f"Storage connection validated successfully "
            f"(endpoint: {self._endpoint_url or 'AWS S3'}, "
            f"region: {self._region or 'default'})"
        )
        return True

    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', '')
        logger.error(f"Storage connection validation failed: {error_code} - {e}")
        raise StorageConnectionError(
            f"Connection validation failed: {error_code}",
            self._endpoint_url
        ) from e
    except BotoCoreError as e:
        logger.error(f"Storage connection error: {e}")
        raise StorageConnectionError(str(e), self._endpoint_url) from e
```

**Additional**: Add configuration validation in `__init__`:
```python
def __init__(self, ...):
    # ... existing code ...

    # Validate configuration
    if self._endpoint_url and not (self._access_key and self._secret_key):
        logger.warning(
            "Custom endpoint specified but credentials missing. "
            "MinIO requires explicit credentials."
        )
```

**Tests**:
- `test_validate_connection_success`
- `test_validate_connection_failure`
- `test_init_warns_on_minio_without_credentials`

---

### Task 8: Add Metrics Tracking Infrastructure

**File**: `pattern_stack/atoms/storage/schemas.py`

**Action**: Create metrics dataclass

**Implementation Guidance**:
```python
from dataclasses import dataclass, field

@dataclass
class StorageMetrics:
    """Storage operation metrics for monitoring and observability."""

    # Operation counts
    upload_count: int = 0
    download_count: int = 0
    delete_count: int = 0
    list_count: int = 0
    copy_count: int = 0
    exists_count: int = 0

    # Data transfer
    bytes_uploaded: int = 0
    bytes_downloaded: int = 0

    # Performance
    total_upload_duration: float = 0.0  # seconds
    total_download_duration: float = 0.0  # seconds

    # Retries
    retry_count: int = 0

    # Bucket access patterns
    bucket_access: dict[str, int] = field(default_factory=dict)

    def record_bucket_access(self, bucket: str) -> None:
        """Record access to a bucket."""
        self.bucket_access[bucket] = self.bucket_access.get(bucket, 0) + 1
```

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Updates**:
1. Add `enable_metrics` parameter to `__init__`
2. Initialize `self._metrics = StorageMetrics()` if enabled
3. Add timing decorators to track durations
4. Record metrics in each operation

**Example Metrics Collection**:
```python
async def upload(self, ...) -> UploadResult:
    start_time = time.time() if self._metrics else None

    # ... existing upload logic ...

    if self._metrics:
        self._metrics.upload_count += 1
        self._metrics.bytes_uploaded += size
        self._metrics.total_upload_duration += time.time() - start_time
        self._metrics.record_bucket_access(bucket)

    return result
```

**Add Methods**:
```python
def get_metrics(self) -> StorageMetrics | None:
    """Get current metrics snapshot."""
    return self._metrics

def reset_metrics(self) -> None:
    """Reset metrics counters (useful for testing)."""
    if self._metrics:
        self._metrics = StorageMetrics()
```

**Tests**:
- `test_metrics_disabled_by_default`
- `test_metrics_track_upload`
- `test_metrics_track_download`
- `test_metrics_track_bucket_access`
- `test_get_metrics_returns_snapshot`
- `test_reset_metrics`

---

### Task 9: Update StorageBase ABC

**File**: `pattern_stack/atoms/storage/base.py`

**Action**: Add new abstract methods to base class

**Implementation Guidance**:
```python
from abc import ABC, abstractmethod

class StorageBase(ABC):
    """Abstract base class for storage backends."""

    # Existing methods...
    @abstractmethod
    async def upload(...) -> UploadResult: ...

    @abstractmethod
    async def download(...) -> bytes: ...

    @abstractmethod
    async def delete(...) -> bool: ...

    # New methods (with default implementations where appropriate)
    @abstractmethod
    async def exists(self, bucket: str, key: str) -> bool:
        """Check if object exists."""
        ...

    @abstractmethod
    async def get_metadata(self, bucket: str, key: str) -> FileMetadata:
        """Get object metadata without downloading content."""
        ...

    @abstractmethod
    async def list_objects(
        self,
        bucket: str,
        prefix: str = "",
        max_keys: int = 1000,
    ) -> list[FileMetadata]:
        """List objects in bucket."""
        ...

    @abstractmethod
    async def copy(
        self,
        source_bucket: str,
        source_key: str,
        dest_bucket: str,
        dest_key: str,
    ) -> UploadResult:
        """Copy object within storage."""
        ...

    async def validate_connection(self) -> bool:
        """Validate connection (optional, backend-specific)."""
        return True  # Default implementation
```

**Tests**: Update base class tests if they exist

---

### Task 10: Integration Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_storage_integration_extended.py`

**Action**: Create integration tests for new operations

**Implementation Guidance**:
```python
"""Integration tests for extended storage operations."""

import pytest
from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.schemas import FileMetadata

pytestmark = [pytest.mark.integration, pytest.mark.minio]


@pytest.fixture
async def storage_with_test_data():
    """Storage with pre-populated test data."""
    async with S3Storage(
        endpoint_url="http://localhost:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        use_ssl=False,
    ) as storage:
        # Upload test files
        await storage.upload("uploads", "test1.txt", b"content1")
        await storage.upload("uploads", "test2.txt", b"content2")
        await storage.upload("uploads", "folder/test3.txt", b"content3")

        yield storage

        # Cleanup
        await storage.delete("uploads", "test1.txt")
        await storage.delete("uploads", "test2.txt")
        await storage.delete("uploads", "folder/test3.txt")


@pytest.mark.asyncio
async def test_integration_exists(storage_with_test_data):
    """Test exists() with real MinIO."""
    assert await storage_with_test_data.exists("uploads", "test1.txt") is True
    assert await storage_with_test_data.exists("uploads", "nonexistent.txt") is False


@pytest.mark.asyncio
async def test_integration_get_metadata(storage_with_test_data):
    """Test get_metadata() with real MinIO."""
    metadata = await storage_with_test_data.get_metadata("uploads", "test1.txt")

    assert isinstance(metadata, FileMetadata)
    assert metadata.key == "test1.txt"
    assert metadata.size == len(b"content1")
    assert metadata.content_type == "text/plain"


@pytest.mark.asyncio
async def test_integration_list_objects(storage_with_test_data):
    """Test list_objects() with real MinIO."""
    objects = await storage_with_test_data.list_objects("uploads")

    assert len(objects) >= 3
    keys = [obj.key for obj in objects]
    assert "test1.txt" in keys
    assert "test2.txt" in keys
    assert "folder/test3.txt" in keys


@pytest.mark.asyncio
async def test_integration_list_with_prefix(storage_with_test_data):
    """Test list_objects() with prefix filtering."""
    objects = await storage_with_test_data.list_objects("uploads", prefix="folder/")

    assert len(objects) == 1
    assert objects[0].key == "folder/test3.txt"


@pytest.mark.asyncio
async def test_integration_copy(storage_with_test_data):
    """Test copy() with real MinIO."""
    result = await storage_with_test_data.copy(
        "uploads", "test1.txt",
        "uploads", "test1-copy.txt"
    )

    assert result.key == "test1-copy.txt"
    assert result.bucket == "uploads"

    # Verify copy exists
    assert await storage_with_test_data.exists("uploads", "test1-copy.txt") is True

    # Cleanup
    await storage_with_test_data.delete("uploads", "test1-copy.txt")


@pytest.mark.asyncio
async def test_integration_validate_connection():
    """Test validate_connection() with real MinIO."""
    async with S3Storage(
        endpoint_url="http://localhost:9000",
        access_key="minioadmin",
        secret_key="minioadmin",
        use_ssl=False,
    ) as storage:
        assert await storage.validate_connection() is True
```

---

## File Changes

### Files to Modify

#### `pattern_stack/atoms/storage/exceptions.py`
**Why**: Rename ConnectionError to avoid shadowing

**Changes**:
- Rename `ConnectionError` → `StorageConnectionError`
- Add `endpoint` parameter to constructor

**Lines affected**: ~10 lines

**Complexity**: Low

#### `pattern_stack/atoms/storage/schemas.py`
**Why**: Add StorageMetrics dataclass

**Changes**:
- Add `StorageMetrics` dataclass with operation counters
- Add bucket access tracking

**Lines affected**: ~40 lines

**Complexity**: Low

#### `pattern_stack/atoms/storage/base.py`
**Why**: Add new abstract methods

**Changes**:
- Add `exists()` abstract method
- Add `get_metadata()` abstract method
- Add `list_objects()` abstract method
- Add `copy()` abstract method
- Add `validate_connection()` with default implementation

**Lines affected**: ~50 lines

**Complexity**: Medium

#### `pattern_stack/atoms/storage/backends/s3.py`
**Why**: Implement all new operations

**Changes**:
- Add `_construct_url()` helper method
- Implement `exists()` method
- Implement `get_metadata()` method
- Implement `list_objects()` method
- Implement `copy()` method
- Implement `validate_connection()` method
- Add metrics tracking to all operations
- Add `enable_metrics` parameter to __init__
- Add `get_metrics()` and `reset_metrics()` methods
- Update all `ConnectionError` → `StorageConnectionError`
- Update `upload()` to use `_construct_url()`

**Lines affected**: ~400 lines (substantial additions)

**Complexity**: High

### Files to Create

#### `pattern_stack/__tests__/atoms/storage/test_storage_integration_extended.py`
**Why**: Integration tests for new operations

**Changes**:
- 10+ integration tests for new methods
- Fixtures with test data setup/teardown

**Lines affected**: ~250 lines

**Complexity**: Medium

### Files to Update (Tests)

#### `pattern_stack/__tests__/atoms/storage/test_s3_backend.py`
**Why**: Update existing tests, add new unit tests

**Changes**:
- Update `ConnectionError` → `StorageConnectionError` imports
- Add 20+ new unit tests for new methods
- Add metrics tracking tests

**Lines affected**: ~500 lines (additions)

**Complexity**: Medium

## Testing Strategy

### Unit Tests (Mocked)

1. **Exception Renaming**:
   - Verify `StorageConnectionError` works correctly
   - Verify endpoint parameter captured

2. **URL Construction**:
   - Virtual-hosted style for AWS S3
   - Path style for MinIO
   - With/without region
   - Auto-detection based on endpoint

3. **exists() Method**:
   - Returns True when object exists
   - Returns False when object not found
   - Raises BucketNotFoundError for invalid bucket

4. **get_metadata() Method**:
   - Parses response correctly
   - Returns FileMetadata schema
   - Raises ObjectNotFoundError when missing

5. **list_objects() Method**:
   - Returns empty list for empty bucket
   - Parses multiple objects correctly
   - Respects max_keys parameter
   - Filters by prefix

6. **copy() Method**:
   - Successful server-side copy
   - Validates source and destination buckets
   - Raises ObjectNotFoundError for missing source

7. **validate_connection() Method**:
   - Returns True on successful connection
   - Raises StorageConnectionError on failure

8. **Metrics Tracking**:
   - Disabled by default
   - Tracks upload/download counts and bytes
   - Tracks durations
   - Tracks bucket access patterns
   - get_metrics() returns snapshot
   - reset_metrics() clears counters

### Integration Tests (MinIO)

1. **Real Object Operations**:
   - Upload, exists, get_metadata, download, delete cycle
   - List objects with actual files
   - Copy between buckets
   - Prefix filtering

2. **Connection Validation**:
   - validate_connection() with real MinIO
   - Invalid credentials handling

3. **URL Generation**:
   - Verify URLs are accessible (path-style for MinIO)

## Dependencies

### No New External Dependencies
All functionality uses existing dependencies from BE-156:
- `aioboto3>=13.0.0`
- `types-aioboto3[s3]>=13.0.0`

### Standard Library Additions
- `time` - for metrics timing
- `dataclasses` - for StorageMetrics

## Validation Commands

```bash
# Run new unit tests
pytest pattern_stack/__tests__/atoms/storage/test_s3_backend.py::test_exists -v
pytest pattern_stack/__tests__/atoms/storage/test_s3_backend.py::test_list_objects -v
pytest pattern_stack/__tests__/atoms/storage/test_s3_backend.py::test_metrics -v

# Run new integration tests (requires MinIO)
make services-up
pytest pattern_stack/__tests__/atoms/storage/test_storage_integration_extended.py -v -m "integration and minio"

# Coverage (target: 95%+)
pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack.atoms.storage --cov-report=term-missing

# Type checking
mypy pattern_stack/atoms/storage/

# Linting
ruff check pattern_stack/atoms/storage/

# Full CI
make test
make validate
```

## Implementation Notes

### Breaking Changes
**NONE** - All changes are backward compatible additions.

Existing code using `upload()`, `download()`, `delete()` continues to work unchanged.

### Migration Guide

#### For Applications Using Storage

**Optional: Enable Metrics**:
```python
# Before (BE-156)
storage = S3Storage(endpoint_url="...")

# After (BE-161, optional)
storage = S3Storage(endpoint_url="...", enable_metrics=True)
metrics = storage.get_metrics()
print(f"Uploads: {metrics.upload_count}, Bytes: {metrics.bytes_uploaded}")
```

**New Operations**:
```python
# Check if file exists before downloading
if await storage.exists("bucket", "file.txt"):
    data = await storage.download("bucket", "file.txt")

# Get metadata without downloading
metadata = await storage.get_metadata("bucket", "file.txt")
print(f"Size: {metadata.size}, Modified: {metadata.last_modified}")

# List files in a folder
files = await storage.list_objects("bucket", prefix="uploads/2024/")
for file in files:
    print(f"{file.key}: {file.size} bytes")

# Copy files within S3
await storage.copy("bucket", "original.txt", "bucket", "backup.txt")

# Validate connection on startup
async with S3Storage(...) as storage:
    await storage.validate_connection()  # Raises if invalid
    # ... use storage ...
```

#### For Code Using Exceptions

**Update Imports**:
```python
# Before (BE-156)
from pattern_stack.atoms.storage.exceptions import ConnectionError

# After (BE-161)
from pattern_stack.atoms.storage.exceptions import StorageConnectionError
```

### Performance Considerations

1. **exists() vs download()**:
   - Use `exists()` to check before downloading - saves bandwidth
   - head_object is much faster than get_object for existence checks

2. **get_metadata() vs download()**:
   - Use when you only need file info, not content
   - 10-100x faster than downloading large files

3. **list_objects() Pagination**:
   - Current implementation returns up to max_keys (1000 default)
   - For > 1000 objects, consider adding pagination support (future enhancement)

4. **copy() Performance**:
   - Server-side copy is very fast (no data transfer)
   - Use for duplicating large files within S3

5. **Metrics Overhead**:
   - Minimal impact when enabled (~microseconds per operation)
   - Disabled by default for zero overhead

### Security Considerations

1. **Metrics Data**:
   - Bucket access patterns could reveal usage information
   - get_metrics() should be restricted in production APIs

2. **URL Generation**:
   - Virtual-hosted URLs prevent bucket name conflicts
   - Path-style URLs work but are being deprecated by AWS

3. **Connection Validation**:
   - Logs endpoint (safe) but NOT credentials
   - Validate on startup to fail fast

## Future Enhancements (Out of Scope)

1. **Pagination for list_objects()**:
   - Support continuation tokens
   - Async generator pattern for large listings

2. **Presigned URLs** (already in BE-157):
   - Already implemented in separate issue

3. **Batch Operations**:
   - Bulk delete
   - Bulk copy

4. **Object Versioning**:
   - List versions
   - Retrieve specific versions

5. **Advanced Metrics**:
   - Percentile latencies (p50, p95, p99)
   - Error rates by operation type
   - Export to monitoring systems (Prometheus, CloudWatch)

## Estimated Effort

**Large** - 8-12 hours implementation + 4-6 hours testing

**Breakdown**:
- Exception renaming: 1 hour
- URL construction: 1 hour
- exists() + get_metadata(): 2 hours
- list_objects(): 2 hours
- copy(): 2 hours
- validate_connection(): 1 hour
- Metrics infrastructure: 3 hours
- Unit tests (20+ tests): 4 hours
- Integration tests: 2 hours
- Documentation and migration guide: 2 hours

**Total**: 12-18 hours

## Success Checklist

- [ ] All new abstract methods added to StorageBase
- [ ] `ConnectionError` renamed to `StorageConnectionError` everywhere
- [ ] URL construction supports both virtual-hosted and path styles
- [ ] `exists()` method implemented with tests
- [ ] `get_metadata()` method implemented with tests
- [ ] `list_objects()` method implemented with tests
- [ ] `copy()` method implemented with tests
- [ ] `validate_connection()` method implemented with tests
- [ ] Metrics tracking infrastructure complete
- [ ] All operations instrumented with metrics
- [ ] `get_metrics()` and `reset_metrics()` methods working
- [ ] 30+ new unit tests passing
- [ ] 10+ new integration tests passing (with MinIO)
- [ ] Coverage ≥95% on storage subsystem
- [ ] mypy --strict passes with zero errors
- [ ] ruff check passes with zero errors
- [ ] Backward compatibility verified (existing code unaffected)
- [ ] Migration guide complete
- [ ] All validation commands pass

## References

### Code References
- PR #230 Review Comments - Claude's recommendations
- `pattern_stack/atoms/storage/backends/s3.py` - Current S3 implementation
- `pattern_stack/atoms/storage/schemas.py` - FileMetadata schema
- `pattern_stack/atoms/cache/backends/redis.py` - health_check pattern

### External Documentation
- [AWS S3 Virtual-Hosted-Style URLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/VirtualHosting.html)
- [boto3 S3 HeadObject](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/head_object.html)
- [boto3 S3 ListObjectsV2](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/list_objects_v2.html)
- [boto3 S3 CopyObject](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/copy_object.html)
