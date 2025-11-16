# Task: Presigned URLs & Advanced S3 Operations

## Metadata
- **Issue**: `BE-157`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15
- **Session**: `2025-11-15_generate-spec_be-157_37c74b`
- **Epic**: BE-154 (Storage Infrastructure Subsystem - Phase 1)
- **Prerequisites**: BE-155 (Foundation), BE-156 (S3 Backend)

## Issue Context

### Problem Statement
The storage subsystem needs to support presigned URL generation for secure, time-limited file access without exposing credentials, and provide efficient file listing capabilities with pagination for handling large S3/MinIO buckets. Applications need to:

- Generate secure download URLs that can be shared with users without exposing AWS/MinIO credentials
- Support configurable expiration times for presigned URLs (default: 1 hour)
- Allow custom response headers (e.g., Content-Disposition for downloads with specific filenames)
- List objects in buckets with pagination support for large result sets (>1000 objects)
- Filter file listings by prefix, date range, and size
- Extract and validate metadata from S3 objects

### Solution Approach
Extend the S3Storage backend class (from BE-156) with:

1. **Presigned URL Generation** using boto3's `generate_presigned_url` method:
   - Implement `get_presigned_url()` for GET operations (downloads)
   - Support configurable expiration (default: 3600 seconds)
   - Allow custom response headers via ResponseContentDisposition
   - Validate generated URLs and handle errors

2. **File Listing Operations** using boto3's `list_objects_v2` with pagination:
   - Implement `list_files()` with pagination support
   - Return FileMetadata objects for each file
   - Support prefix filtering for directory-like structures
   - Optional: filter by date range and size
   - Helper method `list_files_paginated()` for async iteration

3. **Metadata Operations**:
   - Extract metadata from S3 HeadObject responses
   - Support custom metadata on upload (x-amz-meta-*)
   - Validate metadata key/value constraints

### Success Criteria
- ✅ get_presigned_url() generates valid, working URLs
- ✅ Configurable expiration time (default 3600s)
- ✅ Custom response headers supported (Content-Disposition)
- ✅ list_files() returns FileMetadata list
- ✅ Pagination handles >1000 objects efficiently
- ✅ Prefix filtering works correctly
- ✅ Custom metadata on upload supported
- ✅ Unit tests passing (95%+ coverage)
- ✅ Type hints validated by MyPy

### User Impact
- Developers can generate secure, time-limited download links without exposing credentials
- Applications can efficiently browse large S3 buckets with pagination
- Custom metadata enables rich file management features (tags, categories, user info)
- Presigned URLs enable direct browser downloads without proxy servers

## Codebase Analysis

### Relevant Patterns

**Infrastructure Subsystem Pattern** (`atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`):
- Abstract base class with async operations
- Backend implementations with resource cleanup
- Factory pattern for dependency injection
- Configuration-driven backend selection
- Comprehensive error handling with logging

**Cache Subsystem Reference** (`atoms/cache/`):
- Provides complete example of infrastructure subsystem
- Shows async context manager pattern
- Demonstrates factory singleton pattern
- Illustrates integration testing with testcontainers

**Testing Pattern** (`__tests__/atoms/cache/`):
- Unit tests with mocked backends
- Integration tests with testcontainers
- 80%+ coverage requirement (90%+ for storage subsystem)
- Pytest markers: unit, integration, slow

### Similar Implementations

**RedisCache Backend** (`atoms/cache/backends/redis.py`):
- Shows async client initialization pattern
- Resource cleanup in `close()` and `__aexit__()`
- Error handling with logger.warning()
- Connection management with redis.asyncio

**Pattern to Follow for S3Storage**:
```python
class S3Storage(StorageBase):
    def __init__(self, settings: StorageSettings):
        super().__init__()
        self._settings = settings
        # Initialize aioboto3 session (similar to redis.asyncio.Redis)
        import aioboto3
        self._session = aioboto3.Session(
            aws_access_key_id=settings.STORAGE_ACCESS_KEY,
            aws_secret_access_key=settings.STORAGE_SECRET_KEY,
        )
        self._client = None  # Lazy initialization in __aenter__

    async def __aenter__(self):
        # Create S3 client in context
        self._client = await self._session.client(
            's3',
            endpoint_url=self._settings.STORAGE_ENDPOINT,
            region_name=self._settings.STORAGE_REGION,
            use_ssl=self._settings.STORAGE_USE_SSL,
        ).__aenter__()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        # Clean up S3 client
        if self._client:
            await self._client.__aexit__(exc_type, exc_val, exc_tb)
```

### Architectural Constraints

**Layer**: Atoms (domain-agnostic infrastructure)

**Import Rules**:
- Can only import from other atoms
- Prefer imports from `atoms/shared/`
- No imports from features, molecules, or organisms

**Type Safety**:
- MyPy strict mode enforced
- Type hints throughout (Python 3.11+ syntax)
- Use proper generic types
- Self type for context managers

**Async-First**:
- All I/O operations must be async
- Use aioboto3 (not sync boto3)
- Async context managers for resource management

**Error Handling**:
- Custom exceptions in `storage/exceptions.py`
- Log warnings with `pattern_stack.atoms.shared.logging`
- Graceful degradation where possible

## Implementation Plan

### Phase 1: Foundation (Schemas & Exceptions)

**Why**: Need data structures and error types before implementing functionality

**Tasks**:
1. Review schemas from BE-155 (UploadResult, FileMetadata)
   - File: `pattern_stack/atoms/storage/schemas.py`
   - Action: Verify FileMetadata has all fields needed for listing
   - Pattern: Pydantic BaseModel with validation

2. Add custom exceptions for presigned URL operations
   - File: `pattern_stack/atoms/storage/exceptions.py`
   - Action: Add PresignedUrlError, ListFilesError
   - Reference: Similar to cache subsystem error handling

### Phase 2: Core Implementation (Presigned URLs)

**Why**: Core functionality - generate secure, time-limited download URLs

**Tasks**:

1. Implement `get_presigned_url()` method in S3Storage
   - File: `pattern_stack/atoms/storage/backends/s3.py`
   - Action: Add method to S3Storage class
   - Pattern: Use boto3 generate_presigned_url with error handling

2. Add expiration parameter with default
   - File: Same as above
   - Action: Add expires_in parameter (default: 3600)
   - Reference: TTL pattern from cache subsystem

3. Support custom response headers
   - File: Same as above
   - Action: Add response_content_disposition parameter
   - Pattern: Pass as Params to generate_presigned_url

4. Add URL validation helper
   - File: Same as above
   - Action: Validate generated URL format
   - Pattern: Simple regex or urlparse check

### Phase 3: File Listing Implementation

**Why**: Enable efficient bucket browsing with pagination

**Tasks**:

1. Implement `list_files()` with pagination
   - File: `pattern_stack/atoms/storage/backends/s3.py`
   - Action: Use list_objects_v2 with ContinuationToken
   - Pattern: boto3 paginator or manual pagination

2. Convert S3 objects to FileMetadata
   - File: Same as above
   - Action: Map S3 response fields to FileMetadata schema
   - Reference: FileMetadata schema from BE-155

3. Support prefix filtering
   - File: Same as above
   - Action: Add prefix parameter to filter results
   - Pattern: Pass Prefix to list_objects_v2

4. Implement async iterator helper
   - File: Same as above
   - Action: Add list_files_paginated() as async generator
   - Pattern: yield from paginated results

5. Add optional filters (date range, size)
   - File: Same as above
   - Action: Filter results after retrieval
   - Pattern: List comprehension with date/size checks

### Phase 4: Metadata Operations

**Why**: Enable rich file management with custom metadata

**Tasks**:

1. Extract metadata from HeadObject
   - File: `pattern_stack/atoms/storage/backends/s3.py`
   - Action: Add _extract_metadata() helper method
   - Pattern: Parse Metadata dict from response

2. Support custom metadata on upload
   - File: Same as above
   - Action: Extend upload() method (from BE-156)
   - Pattern: Add Metadata parameter to put_object

3. Add metadata validation
   - File: `pattern_stack/atoms/storage/schemas.py` or `backends/s3.py`
   - Action: Validate metadata keys (x-amz-meta-* format)
   - Pattern: Pydantic validator or simple check

### Phase 5: Testing

**Why**: Ensure functionality works correctly with high coverage

**Tasks**:

1. Unit tests for presigned URL generation
   - File: `pattern_stack/__tests__/atoms/storage/test_presigned_urls.py`
   - Action: Mock generate_presigned_url, test parameters
   - Pattern: pytest-mock with assertions

2. Unit tests for file listing
   - File: `pattern_stack/__tests__/atoms/storage/test_file_listing.py`
   - Action: Mock list_objects_v2, test pagination
   - Pattern: Mock continuation tokens, verify results

3. Integration tests with MinIO
   - File: `pattern_stack/__tests__/atoms/storage/test_s3_integration.py`
   - Action: Use MinIO testcontainer, test real operations
   - Pattern: Similar to test_redis_backend.py

4. Test edge cases
   - Files: Same as above
   - Action: Empty buckets, invalid URLs, large listings
   - Pattern: Parametrized tests with pytest.mark.parametrize

## Detailed Task Breakdown

### Task 1: Add Custom Exceptions

**File**: `pattern_stack/atoms/storage/exceptions.py`

**Action**: Create custom exception classes for storage operations

**Implementation Guidance**:
```python
"""Custom exceptions for storage subsystem."""

class StorageError(Exception):
    """Base exception for storage operations."""
    pass

class BucketNotFoundError(StorageError):
    """Raised when bucket doesn't exist."""
    pass

class ObjectNotFoundError(StorageError):
    """Raised when object doesn't exist."""
    pass

class UploadError(StorageError):
    """Raised when upload fails."""
    pass

class DownloadError(StorageError):
    """Raised when download fails."""
    pass

class PresignedUrlError(StorageError):
    """Raised when presigned URL generation fails."""
    pass

class ListFilesError(StorageError):
    """Raised when file listing fails."""
    pass

class MetadataError(StorageError):
    """Raised when metadata operation fails."""
    pass
```

**Reference**: Cache subsystem doesn't have exceptions.py, but this is standard practice

**Tests**: Create `test_exceptions.py` to verify exception hierarchy

---

### Task 2: Implement get_presigned_url() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Add presigned URL generation to S3Storage class

**Implementation Guidance**:
```python
async def get_presigned_url(
    self,
    bucket: str,
    key: str,
    expires_in: int = 3600,
    response_content_disposition: str | None = None,
) -> str:
    """Generate presigned URL for downloading an object.

    Args:
        bucket: S3 bucket name
        key: Object key (path)
        expires_in: URL expiration time in seconds (default: 3600 = 1 hour)
        response_content_disposition: Optional Content-Disposition header
            for download (e.g., 'attachment; filename="file.pdf"')

    Returns:
        Presigned URL string

    Raises:
        PresignedUrlError: If URL generation fails
        ObjectNotFoundError: If object doesn't exist
    """
    if not self._client:
        raise StorageError("S3 client not initialized. Use async with context.")

    try:
        # Build parameters for presigned URL
        params = {
            'Bucket': bucket,
            'Key': key,
        }

        # Add custom response headers if specified
        if response_content_disposition:
            params['ResponseContentDisposition'] = response_content_disposition

        # Generate presigned URL
        url = await self._client.generate_presigned_url(
            ClientMethod='get_object',
            Params=params,
            ExpiresIn=expires_in,
        )

        logger.debug(f"Generated presigned URL for {bucket}/{key}, expires in {expires_in}s")
        return url

    except self._client.exceptions.NoSuchKey:
        raise ObjectNotFoundError(f"Object not found: {bucket}/{key}")
    except Exception as e:
        logger.warning(f"Failed to generate presigned URL for {bucket}/{key}: {e}")
        raise PresignedUrlError(f"Presigned URL generation failed: {e}") from e
```

**Reference**: boto3 documentation for generate_presigned_url

**Tests**:
- Test basic URL generation (mocked)
- Test custom expiration
- Test custom Content-Disposition
- Test error handling (bucket not found, object not found)

---

### Task 3: Implement list_files() Method

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Add file listing with pagination support

**Implementation Guidance**:
```python
async def list_files(
    self,
    bucket: str,
    prefix: str = "",
    max_results: int | None = None,
) -> list[FileMetadata]:
    """List files in a bucket with optional prefix filtering.

    Args:
        bucket: S3 bucket name
        prefix: Optional prefix to filter results (e.g., "uploads/2024/")
        max_results: Maximum number of results to return (None = all)

    Returns:
        List of FileMetadata objects

    Raises:
        ListFilesError: If listing fails
        BucketNotFoundError: If bucket doesn't exist
    """
    if not self._client:
        raise StorageError("S3 client not initialized. Use async with context.")

    try:
        results: list[FileMetadata] = []
        continuation_token: str | None = None

        while True:
            # Build list_objects_v2 parameters
            params: dict[str, Any] = {
                'Bucket': bucket,
                'Prefix': prefix,
            }

            if continuation_token:
                params['ContinuationToken'] = continuation_token

            if max_results:
                remaining = max_results - len(results)
                if remaining <= 0:
                    break
                params['MaxKeys'] = min(remaining, 1000)  # S3 max is 1000

            # List objects
            response = await self._client.list_objects_v2(**params)

            # Convert S3 objects to FileMetadata
            if 'Contents' in response:
                for obj in response['Contents']:
                    file_meta = FileMetadata(
                        bucket=bucket,
                        key=obj['Key'],
                        size=obj['Size'],
                        last_modified=obj['LastModified'],
                        etag=obj['ETag'].strip('"'),  # Remove quotes
                        content_type=obj.get('ContentType'),  # May not be present
                    )
                    results.append(file_meta)

            # Check if there are more results
            if response.get('IsTruncated'):
                continuation_token = response.get('NextContinuationToken')
            else:
                break

        logger.debug(f"Listed {len(results)} files in {bucket} with prefix '{prefix}'")
        return results

    except self._client.exceptions.NoSuchBucket:
        raise BucketNotFoundError(f"Bucket not found: {bucket}")
    except Exception as e:
        logger.warning(f"Failed to list files in {bucket}: {e}")
        raise ListFilesError(f"File listing failed: {e}") from e
```

**Reference**: boto3 list_objects_v2 documentation

**Tests**:
- Test empty bucket returns empty list
- Test listing with files
- Test prefix filtering
- Test pagination with >1000 objects (mocked)
- Test max_results limit

---

### Task 4: Implement list_files_paginated() Async Iterator

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Add async generator for memory-efficient iteration

**Implementation Guidance**:
```python
async def list_files_paginated(
    self,
    bucket: str,
    prefix: str = "",
    page_size: int = 1000,
) -> AsyncIterator[FileMetadata]:
    """Async iterator for listing files in large buckets.

    Args:
        bucket: S3 bucket name
        prefix: Optional prefix to filter results
        page_size: Number of objects per page (max 1000)

    Yields:
        FileMetadata objects one at a time

    Raises:
        ListFilesError: If listing fails
        BucketNotFoundError: If bucket doesn't exist
    """
    if not self._client:
        raise StorageError("S3 client not initialized. Use async with context.")

    try:
        continuation_token: str | None = None

        while True:
            # Build list_objects_v2 parameters
            params: dict[str, Any] = {
                'Bucket': bucket,
                'Prefix': prefix,
                'MaxKeys': min(page_size, 1000),
            }

            if continuation_token:
                params['ContinuationToken'] = continuation_token

            # List objects
            response = await self._client.list_objects_v2(**params)

            # Yield FileMetadata objects one at a time
            if 'Contents' in response:
                for obj in response['Contents']:
                    file_meta = FileMetadata(
                        bucket=bucket,
                        key=obj['Key'],
                        size=obj['Size'],
                        last_modified=obj['LastModified'],
                        etag=obj['ETag'].strip('"'),
                        content_type=obj.get('ContentType'),
                    )
                    yield file_meta

            # Check if there are more results
            if response.get('IsTruncated'):
                continuation_token = response.get('NextContinuationToken')
            else:
                break

    except self._client.exceptions.NoSuchBucket:
        raise BucketNotFoundError(f"Bucket not found: {bucket}")
    except Exception as e:
        logger.warning(f"Failed to paginate files in {bucket}: {e}")
        raise ListFilesError(f"File pagination failed: {e}") from e
```

**Reference**: Python async generators

**Tests**:
- Test iteration over multiple pages
- Test memory efficiency (doesn't load all at once)

---

### Task 5: Add Metadata Support to upload()

**File**: `pattern_stack/atoms/storage/backends/s3.py`

**Action**: Extend existing upload() method (from BE-156) with metadata parameter

**Implementation Guidance**:
```python
async def upload(
    self,
    file: bytes | BinaryIO,
    category: str,
    filename: str,
    metadata: dict[str, str] | None = None,
) -> UploadResult:
    """Upload file to S3 with optional metadata.

    Args:
        file: File content (bytes or file-like object)
        category: Category for bucket routing (e.g., "attachments")
        filename: Destination filename
        metadata: Optional custom metadata (key-value pairs)
            Note: S3 will prefix keys with 'x-amz-meta-'

    Returns:
        UploadResult with bucket, key, URL, etc.

    Raises:
        UploadError: If upload fails
        MetadataError: If metadata format is invalid
    """
    # ... existing upload logic from BE-156 ...

    # Validate metadata if provided
    if metadata:
        validated_metadata = self._validate_metadata(metadata)
    else:
        validated_metadata = {}

    # Build put_object parameters
    params = {
        'Bucket': bucket,
        'Key': key,
        'Body': file_content,
        'ContentType': content_type,
    }

    # Add metadata if present
    if validated_metadata:
        params['Metadata'] = validated_metadata

    # Upload to S3
    await self._client.put_object(**params)

    # ... rest of upload logic ...
```

**Helper Method**:
```python
def _validate_metadata(self, metadata: dict[str, str]) -> dict[str, str]:
    """Validate metadata keys and values.

    S3 metadata keys:
    - Must be valid HTTP header names
    - S3 automatically prefixes with 'x-amz-meta-'
    - Total metadata size limit: 2KB

    Args:
        metadata: Dictionary of metadata key-value pairs

    Returns:
        Validated metadata dictionary

    Raises:
        MetadataError: If metadata is invalid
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
        if any(char in key for char in ['\n', '\r', '\0']):
            raise MetadataError(f"Invalid characters in metadata key: {key}")

        validated[key] = value

    # Check total size (approximate, S3 limit is 2KB)
    total_size = sum(len(k) + len(v) for k, v in validated.items())
    if total_size > 2000:  # Leave some margin
        raise MetadataError(f"Total metadata size ({total_size} bytes) exceeds limit")

    return validated
```

**Reference**: S3 metadata documentation

**Tests**:
- Test upload with valid metadata
- Test metadata validation (invalid keys, too large)
- Test metadata retrieval after upload

---

### Task 6: Update StorageBase Abstract Class

**File**: `pattern_stack/atoms/storage/base.py`

**Action**: Add abstract methods for new operations

**Implementation Guidance**:
```python
from abc import ABC, abstractmethod
from typing import AsyncIterator

class StorageBase(ABC):
    """Abstract base class for storage implementations."""

    # ... existing methods from BE-155 ...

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
            bucket: Storage bucket name
            key: Object key (path)
            expires_in: URL expiration time in seconds (default: 3600)
            response_content_disposition: Optional Content-Disposition header

        Returns:
            Presigned URL string

        Raises:
            PresignedUrlError: If URL generation fails
            ObjectNotFoundError: If object doesn't exist
        """
        raise NotImplementedError

    @abstractmethod
    async def list_files(
        self,
        bucket: str,
        prefix: str = "",
        max_results: int | None = None,
    ) -> list[FileMetadata]:
        """List files in a bucket with optional prefix filtering.

        Args:
            bucket: Storage bucket name
            prefix: Optional prefix to filter results
            max_results: Maximum number of results to return (None = all)

        Returns:
            List of FileMetadata objects

        Raises:
            ListFilesError: If listing fails
            BucketNotFoundError: If bucket doesn't exist
        """
        raise NotImplementedError

    @abstractmethod
    async def list_files_paginated(
        self,
        bucket: str,
        prefix: str = "",
        page_size: int = 1000,
    ) -> AsyncIterator[FileMetadata]:
        """Async iterator for listing files in large buckets.

        Args:
            bucket: Storage bucket name
            prefix: Optional prefix to filter results
            page_size: Number of objects per page

        Yields:
            FileMetadata objects one at a time

        Raises:
            ListFilesError: If listing fails
            BucketNotFoundError: If bucket doesn't exist
        """
        raise NotImplementedError
        # Note: This is for type checking. Implementations should use:
        # async for file in storage.list_files_paginated(...):
        #     ...
        yield  # pragma: no cover
```

**Reference**: Cache base.py for abstract method pattern

**Tests**: Verify abstract methods in test_base_contract.py

## File Changes

### Files to Modify

#### `pattern_stack/atoms/storage/base.py`
**Why**: Add abstract methods for presigned URLs and file listing

**Changes**:
- Add `get_presigned_url()` abstract method
- Add `list_files()` abstract method
- Add `list_files_paginated()` abstract method
- Import AsyncIterator type

**Lines affected**: ~30 lines added

**Complexity**: Low (just method signatures)

---

#### `pattern_stack/atoms/storage/backends/s3.py`
**Why**: Implement presigned URL and file listing functionality

**Changes**:
- Implement `get_presigned_url()` method (~40 lines)
- Implement `list_files()` method (~60 lines)
- Implement `list_files_paginated()` async generator (~50 lines)
- Add `_validate_metadata()` helper method (~30 lines)
- Extend `upload()` method with metadata parameter (~10 lines)

**Lines affected**: ~190 lines added/modified

**Complexity**: Medium-High (boto3 API usage, pagination logic)

---

#### `pattern_stack/atoms/storage/schemas.py`
**Why**: Ensure FileMetadata has all required fields

**Changes**:
- Verify FileMetadata schema from BE-155
- Add content_type field if not present
- Ensure last_modified is datetime type

**Lines affected**: ~5 lines (verification/minor updates)

**Complexity**: Low

### Files to Create

#### `pattern_stack/atoms/storage/exceptions.py`
**Why**: Custom exception classes for error handling

**Structure**:
```python
"""Custom exceptions for storage subsystem."""

class StorageError(Exception):
    """Base exception for storage operations."""
    pass

class BucketNotFoundError(StorageError):
    """Raised when bucket doesn't exist."""
    pass

class ObjectNotFoundError(StorageError):
    """Raised when object doesn't exist."""
    pass

class UploadError(StorageError):
    """Raised when upload fails."""
    pass

class DownloadError(StorageError):
    """Raised when download fails."""
    pass

class PresignedUrlError(StorageError):
    """Raised when presigned URL generation fails."""
    pass

class ListFilesError(StorageError):
    """Raised when file listing fails."""
    pass

class MetadataError(StorageError):
    """Raised when metadata operation fails."""
    pass
```

**Pattern**: Standard Python exception hierarchy

---

#### `pattern_stack/__tests__/atoms/storage/test_presigned_urls.py`
**Why**: Unit tests for presigned URL functionality

**Structure**:
```python
"""Unit tests for presigned URL generation."""

import pytest
from unittest.mock import AsyncMock, MagicMock
from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import PresignedUrlError, ObjectNotFoundError

pytestmark = pytest.mark.unit

@pytest.fixture
def mock_s3_client():
    """Mock aioboto3 S3 client."""
    client = AsyncMock()
    client.generate_presigned_url = AsyncMock(return_value="https://s3.example.com/...")
    return client

@pytest.mark.asyncio
async def test_get_presigned_url_basic(mock_s3_client):
    """Test basic presigned URL generation."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_get_presigned_url_custom_expiration(mock_s3_client):
    """Test custom expiration time."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_get_presigned_url_content_disposition(mock_s3_client):
    """Test custom Content-Disposition header."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_get_presigned_url_object_not_found(mock_s3_client):
    """Test error when object doesn't exist."""
    # ... test implementation ...
```

**Pattern**: Based on test_redis_backend.py

---

#### `pattern_stack/__tests__/atoms/storage/test_file_listing.py`
**Why**: Unit tests for file listing functionality

**Structure**:
```python
"""Unit tests for file listing operations."""

import pytest
from unittest.mock import AsyncMock
from datetime import datetime
from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.schemas import FileMetadata

pytestmark = pytest.mark.unit

@pytest.fixture
def mock_list_response():
    """Mock list_objects_v2 response."""
    return {
        'Contents': [
            {
                'Key': 'file1.txt',
                'Size': 1024,
                'LastModified': datetime(2024, 1, 1),
                'ETag': '"abc123"',
            },
            # ... more files ...
        ],
        'IsTruncated': False,
    }

@pytest.mark.asyncio
async def test_list_files_basic(mock_s3_client, mock_list_response):
    """Test basic file listing."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_list_files_empty_bucket(mock_s3_client):
    """Test listing empty bucket."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_list_files_with_prefix(mock_s3_client):
    """Test prefix filtering."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_list_files_pagination(mock_s3_client):
    """Test pagination with >1000 objects."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_list_files_paginated_iterator(mock_s3_client):
    """Test async iterator for pagination."""
    # ... test implementation ...
```

**Pattern**: Based on cache test patterns

---

#### `pattern_stack/__tests__/atoms/storage/test_s3_integration.py`
**Why**: Integration tests with actual MinIO

**Structure**:
```python
"""Integration tests for S3 storage with MinIO."""

import pytest
import os
from testcontainers.generic import GenericContainer

try:
    HAS_TESTCONTAINERS = True
except ImportError:
    HAS_TESTCONTAINERS = False

pytestmark = pytest.mark.integration

@pytest.fixture(scope="session")
def minio_container():
    """Start MinIO container for testing."""
    if not HAS_TESTCONTAINERS:
        pytest.skip("Testcontainers not available")

    with GenericContainer("minio/minio:latest") as container:
        container.with_env("MINIO_ROOT_USER", "minioadmin")
        container.with_env("MINIO_ROOT_PASSWORD", "minioadmin")
        container.with_command("server /data")
        container.with_exposed_ports(9000)
        container.start()

        host = container.get_container_host_ip()
        port = container.get_exposed_port(9000)
        endpoint = f"http://{host}:{port}"

        yield endpoint

@pytest.mark.asyncio
async def test_presigned_url_integration(minio_container):
    """Test presigned URL with real MinIO."""
    # ... test implementation ...

@pytest.mark.asyncio
async def test_file_listing_integration(minio_container):
    """Test file listing with real MinIO."""
    # ... test implementation ...
```

**Pattern**: Based on test_redis_backend.py testcontainer pattern

## Testing Strategy

### Unit Tests

#### File: `test_presigned_urls.py`

**Test Cases**:

1. **test_get_presigned_url_basic**
   - Setup: Mock S3 client with generate_presigned_url returning URL
   - Action: Call get_presigned_url("bucket", "key")
   - Assert: Returns URL string, client called with correct parameters

2. **test_get_presigned_url_custom_expiration**
   - Setup: Same mock setup
   - Action: Call get_presigned_url("bucket", "key", expires_in=7200)
   - Assert: Client called with ExpiresIn=7200

3. **test_get_presigned_url_content_disposition**
   - Setup: Same mock setup
   - Action: Call with response_content_disposition='attachment; filename="test.pdf"'
   - Assert: Params include ResponseContentDisposition

4. **test_get_presigned_url_object_not_found**
   - Setup: Mock raises NoSuchKey exception
   - Action: Call get_presigned_url("bucket", "nonexistent")
   - Assert: Raises ObjectNotFoundError

5. **test_get_presigned_url_client_not_initialized**
   - Setup: S3Storage without entering context
   - Action: Call get_presigned_url()
   - Assert: Raises StorageError

---

#### File: `test_file_listing.py`

**Test Cases**:

1. **test_list_files_basic**
   - Setup: Mock list_objects_v2 returning 3 files
   - Action: Call list_files("bucket")
   - Assert: Returns 3 FileMetadata objects with correct fields

2. **test_list_files_empty_bucket**
   - Setup: Mock returns empty Contents
   - Action: Call list_files("bucket")
   - Assert: Returns empty list

3. **test_list_files_with_prefix**
   - Setup: Mock returns filtered results
   - Action: Call list_files("bucket", prefix="uploads/")
   - Assert: Client called with Prefix="uploads/"

4. **test_list_files_pagination**
   - Setup: Mock returns IsTruncated=True first, then False
   - Action: Call list_files("bucket")
   - Assert: Client called twice with continuation token

5. **test_list_files_max_results**
   - Setup: Mock returns many files
   - Action: Call list_files("bucket", max_results=10)
   - Assert: Returns exactly 10 results, respects limit

6. **test_list_files_paginated_iterator**
   - Setup: Mock pagination with 2 pages
   - Action: Iterate with async for file in list_files_paginated()
   - Assert: Yields all files across pages

7. **test_list_files_bucket_not_found**
   - Setup: Mock raises NoSuchBucket
   - Action: Call list_files("nonexistent")
   - Assert: Raises BucketNotFoundError

---

#### File: `test_metadata.py`

**Test Cases**:

1. **test_upload_with_metadata**
   - Setup: Mock S3 client
   - Action: Upload file with metadata={"user": "123", "category": "docs"}
   - Assert: put_object called with Metadata dict

2. **test_validate_metadata_valid**
   - Setup: Valid metadata dict
   - Action: Call _validate_metadata()
   - Assert: Returns validated dict

3. **test_validate_metadata_invalid_key**
   - Setup: Metadata with invalid key (contains newline)
   - Action: Call _validate_metadata()
   - Assert: Raises MetadataError

4. **test_validate_metadata_too_large**
   - Setup: Metadata exceeding 2KB
   - Action: Call _validate_metadata()
   - Assert: Raises MetadataError

5. **test_validate_metadata_non_string_value**
   - Setup: Metadata with integer value
   - Action: Call _validate_metadata()
   - Assert: Raises MetadataError

### Integration Tests

#### File: `test_s3_integration.py`

**Test Cases**:

1. **test_presigned_url_download_works**
   - Setup: Upload file to MinIO, generate presigned URL
   - Action: Use httpx to GET the presigned URL
   - Assert: Downloads file successfully, content matches

2. **test_file_listing_with_actual_files**
   - Setup: Upload 5 files to MinIO bucket
   - Action: Call list_files()
   - Assert: Returns 5 FileMetadata objects

3. **test_pagination_with_many_files**
   - Setup: Upload 1500 files (if feasible, or mock)
   - Action: Call list_files() and list_files_paginated()
   - Assert: Both return all files, iterator is memory-efficient

4. **test_metadata_roundtrip**
   - Setup: Upload file with custom metadata
   - Action: Download and inspect metadata
   - Assert: Metadata preserved

### Edge Cases

1. **Empty bucket**
   - Scenario: List files in empty bucket
   - Expected: Returns empty list
   - Test: test_list_files_empty_bucket

2. **Invalid presigned URL request**
   - Scenario: Object doesn't exist
   - Expected: Raises ObjectNotFoundError
   - Test: test_get_presigned_url_object_not_found

3. **Large file listing (>10,000 objects)**
   - Scenario: Bucket with many objects
   - Expected: Pagination handles efficiently
   - Test: test_list_files_pagination (mocked)

4. **Expired presigned URL**
   - Scenario: Generate URL with expires_in=1, wait 2 seconds
   - Expected: URL returns 403 Forbidden
   - Test: Integration test (slow)

5. **Metadata with special characters**
   - Scenario: Metadata keys with Unicode
   - Expected: Validated or rejected appropriately
   - Test: test_validate_metadata_special_chars

## Dependencies

### Existing Dependencies Used
- `pydantic>=2.0.0` - For FileMetadata, UploadResult schemas (already in project)
- `pydantic-settings>=2.0.0` - For StorageSettings (already in project)

### New Dependencies Needed

**Production** (add to `[project.dependencies]`):
- `aioboto3>=13.0.0` - Async S3 client library

**Development** (add to `[project.optional-dependencies.dev]`):
- `types-aioboto3[s3]>=13.0.0` - Type stubs for MyPy

**Testing** (already available):
- `pytest-mock>=3.11.0` - For mocking aioboto3 client
- `testcontainers` - Base package already installed

**Installation commands**:
```bash
# Add production dependency
uv add aioboto3>=13.0.0

# Add dev dependency
uv add --dev types-aioboto3[s3]>=13.0.0

# Sync dependencies
uv sync --extra dev --extra test
```

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all storage tests with coverage
pytest pattern_stack/__tests__/atoms/storage/ -v --cov=pattern_stack.atoms.storage --cov-report=term-missing

# Run only unit tests (fast)
pytest pattern_stack/__tests__/atoms/storage/ -m unit -v

# Run integration tests with MinIO
pytest pattern_stack/__tests__/atoms/storage/ -m integration -v

# Run type checking
mypy pattern_stack/atoms/storage/

# Run linting
ruff check pattern_stack/atoms/storage/

# Run all quality checks
make ci

# Run specific test file
pytest pattern_stack/__tests__/atoms/storage/test_presigned_urls.py -v

# Run with coverage report
pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack.atoms.storage --cov-report=html
```

All commands must pass with:
- Zero errors
- 95%+ test coverage on storage subsystem
- All type hints validated
- All tests passing

## Implementation Notes

### Important Gotchas

**1. aioboto3 Context Management**
- aioboto3 Session and clients MUST be used with async context managers
- Don't call `generate_presigned_url` on a sync client
- Always check `self._client` is initialized before use

**2. Boto3 Presigned URL Caveats**
- `generate_presigned_url` is **synchronous** even in aioboto3
- It doesn't make an API call, just generates a signed URL
- The URL is only valid if credentials are correct at generation time
- ExpiresIn maximum is 604800 seconds (7 days) for SigV4

**3. S3 Pagination Quirks**
- `list_objects_v2` returns max 1000 objects per call
- `IsTruncated=True` means more results available
- Use `NextContinuationToken` for next page
- Empty bucket returns no 'Contents' key (not empty list)

**4. Metadata Limitations**
- S3 metadata total size limit: 2KB
- Keys are automatically prefixed with 'x-amz-meta-'
- Metadata keys must be valid HTTP headers
- Values must be strings (no nested objects)

**5. MinIO vs AWS S3 Differences**
- MinIO is S3-compatible but may have subtle differences
- Always test with both if deploying to AWS
- MinIO Console runs on port 9001 (API on 9000)
- Default credentials: minioadmin/minioadmin

**6. Testing Async Generators**
- Use `async for` in tests, not `await`
- Can collect to list with: `[x async for x in generator()]`
- Remember to mock pagination properly (IsTruncated)

### Performance Considerations

**1. Presigned URL Generation**
- Very fast (no API call)
- Can be cached if same object/expiration requested multiple times
- Consider rate limiting for public-facing URL generation

**2. File Listing**
- Large buckets (>10,000 objects) can be slow
- Use `list_files_paginated()` for better memory efficiency
- Consider caching frequently-accessed listings
- Prefix filtering significantly improves performance

**3. Pagination Best Practices**
- Use `page_size=1000` for maximum throughput
- Don't fetch all pages if only need first N results
- Consider implementing `max_results` limit

### Security Considerations

**1. Presigned URLs**
- URLs grant temporary access without authentication
- Don't log presigned URLs (contain signature)
- Validate expires_in parameter (don't allow excessive expiration)
- Consider IP restrictions in production (via bucket policy)

**2. Metadata**
- Don't store sensitive data in metadata (it's not encrypted separately)
- Validate metadata to prevent injection attacks
- Sanitize user-provided metadata keys/values

**3. Bucket Access**
- Ensure bucket policies restrict access appropriately
- Don't expose bucket names in error messages
- Use MinIO for dev, AWS S3 for production with proper IAM

### Future Enhancements

**1. Presigned POST URLs**
- Allow direct browser uploads
- Implement `get_presigned_post()` method
- Support upload policies (size limits, content-type restrictions)

**2. Advanced Filtering**
- Filter by date range (LastModified)
- Filter by size range
- Filter by content type
- Implement in-memory filtering post-fetch

**3. Multipart Upload Support**
- For large files (>100MB)
- Implement `upload_multipart()` method
- Progress tracking

**4. Object Versioning**
- List object versions
- Generate presigned URLs for specific versions
- Restore previous versions

**5. Lifecycle Management**
- Transition to cold storage after N days
- Automatic deletion policies
- Archive old files

## References

### Code References
- `pattern_stack/atoms/cache/base.py:19-101` - Abstract base class pattern with context manager
- `pattern_stack/atoms/cache/backends/redis.py:26-182` - Backend implementation with resource cleanup
- `pattern_stack/atoms/cache/factory.py` - Factory singleton pattern
- `pattern_stack/__tests__/atoms/cache/test_redis_backend.py:28-40` - Testcontainers fixture pattern

### Documentation
- `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Infrastructure subsystem pattern
- boto3 documentation: `generate_presigned_url` - https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/generate_presigned_url.html
- boto3 documentation: `list_objects_v2` - https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/list_objects_v2.html
- aioboto3 GitHub: https://github.com/terrycain/aioboto3
- S3 Metadata documentation: https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html

## Estimated Effort

**Size**: Medium-Large

**Breakdown**:
- Implementation: 4-6 hours
  - Presigned URLs: 1-2 hours
  - File listing: 2-3 hours
  - Metadata operations: 1 hour
- Testing: 3-4 hours
  - Unit tests: 2-3 hours
  - Integration tests: 1-2 hours
- Documentation: 1 hour

**Total**: 8-11 hours

**Complexity Factors**:
- Requires understanding boto3 API
- Pagination logic can be tricky
- Integration testing with MinIO
- Type hints for async generators

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Prerequisites**:
- ✅ BE-155 must be implemented first (StorageBase, schemas, config)
- ✅ BE-156 must be implemented first (S3Storage class, upload/download)

**Next Steps**:
1. Ensure BE-155 and BE-156 are completed
2. Run `/implement BE-157` to begin TDD implementation
3. Follow test-first approach as outlined in spec
4. Validate with `make test` and `make ci`
5. Create PR when all tests pass and coverage ≥95%
