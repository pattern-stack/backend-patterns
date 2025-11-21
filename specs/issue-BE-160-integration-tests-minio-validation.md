# Feature: Integration Tests & MinIO Validation

## Metadata
- **Issue**: `BE-160`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T02:22:00Z
- **Session**: `2025-11-15_generate-spec_be-160_b24f8d`
- **Parent Epic**: BE-154: Storage Infrastructure Subsystem - Phase 1
- **Dependencies**: BE-155, BE-156, BE-157, BE-158, BE-159 (must be completed first)

## Issue Context

### Problem Statement
The storage subsystem requires comprehensive integration testing with real MinIO infrastructure to validate end-to-end workflows and ensure production readiness. Unit tests alone cannot catch integration issues like network failures, S3 protocol compliance, bucket permissions, or presigned URL generation. Without integration tests, we risk deploying a storage subsystem that works in isolation but fails with real S3-compatible storage.

### Solution Approach
Create a comprehensive integration test suite that exercises all storage operations against a real MinIO instance using the existing docker-compose service. Tests will validate basic operations (upload/download/delete), bucket routing, presigned URLs, file listing with pagination, error handling, and context manager cleanup. Tests will use fixtures for MinIO configuration and test data generation, following the established pattern from the cache subsystem's Redis integration tests.

### Success Criteria
- All integration tests passing with real MinIO service
- Upload/download cycle verified with byte-perfect integrity
- Bucket routing validated for all categories (attachments, templates, unknown)
- Presigned URLs functional with expiration and custom headers
- File listing with pagination working for large sets (>1000 files)
- Error handling tested (network failures, missing files, invalid buckets)
- Context manager cleanup verified
- Tests marked with `@pytest.mark.integration`
- Test coverage >90% on integration paths
- Performance benchmarks documented (optional)

## Codebase Analysis

### Relevant Patterns

**Infrastructure Subsystem Pattern** (from `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`):
- Abstract base class defining contract (StorageBase)
- Factory pattern with singleton (get_storage, reset_storage)
- Configuration-driven backend selection
- Async context manager support
- Public API with convenience functions

**Integration Testing Pattern** (from cache/Redis tests):
- Session-scoped fixtures for external services
- Auto-configuration via environment variables
- Factory reset before each test
- Test markers for selective execution
- Health check validation

**Testcontainers Pattern** (from database fixtures):
- Session-scoped container lifecycle
- Automatic cleanup on teardown
- URL generation from container
- Fallback to environment URL if available

### Similar Implementations

**Reference: Cache Redis Integration Tests** (`pattern_stack/__tests__/atoms/cache/test_redis_backend.py`):
- Provides exact template for external service integration testing
- Shows fixture pattern for service URL (env var or testcontainers)
- Demonstrates auto-configuration via environment variables
- Uses `@pytest.mark.redis` for selective running
- Tests CRUD cycle, namespace isolation, type constraints

**Reference: Database Integration Tests** (`pattern_stack/__tests__/integration/test_event_auto_config_integration.py`):
- Shows integration test class structure
- Demonstrates `@pytest.mark.integration` and `@pytest.mark.postgres` usage
- Uses database fixtures (database_url, db) from testcontainers
- Tests end-to-end persistence and retrieval

**Reference: PostgreSQL Fixtures** (`pattern_stack/testing/fixtures/database.py`):
- Session-scoped PostgresContainer with automatic cleanup
- Database URL extraction and driver conversion
- Function-scoped engine and session for test isolation

### Architectural Constraints

1. **Atoms-Only Dependencies**: Storage subsystem can only import from other atoms
2. **Async-First**: All storage operations must be async
3. **Type Safety**: Full type hints required, validated by MyPy
4. **Test Markers**: Must use `@pytest.mark.integration` for integration tests
5. **Coverage Requirement**: Minimum 80% overall, >90% for integration paths
6. **Infrastructure Subsystem Pattern**: Must follow cache subsystem pattern exactly

## Implementation Plan

### Phase 1: Test Infrastructure Setup

**Why**: Before writing tests, we need fixtures for MinIO access and test data generation.

**Tasks**:

1. **Create MinIO fixtures in conftest.py**
   - File: `pattern_stack/__tests__/atoms/storage/conftest.py`
   - Action: Create session-scoped fixtures for MinIO URL and configuration
   - Pattern: Follow `test_redis_backend.py` fixture pattern
   - Details:
     - `minio_url()` fixture: Use env var or docker-compose default
     - `storage_settings()` fixture: Pre-configured StorageSettings for tests
     - `configure_storage_for_minio()` autouse fixture: Set env vars, reset factory
     - Cleanup: Reset storage factory after each test

2. **Create test data fixtures**
   - File: `pattern_stack/__tests__/atoms/storage/conftest.py`
   - Action: Generate fixtures for various file types and sizes
   - Pattern: Use pytest fixture factories
   - Details:
     - `small_text_file()`: UTF-8 text <1KB
     - `medium_binary_file()`: Binary data ~1MB
     - `large_binary_file()`: Binary data ~10MB (marked slow)
     - `sample_image()`: Small PNG/JPEG for realistic testing
     - `sample_metadata()`: Common metadata dict

3. **Update MinIO init script for test buckets**
   - File: `docker/minio/init.sh`
   - Action: Add `sales-patterns` bucket creation
   - Pattern: Follow existing bucket creation pattern
   - Details:
     ```bash
     mc mb local/sales-patterns --ignore-existing
     ```

4. **Add pytest marker for MinIO tests**
   - File: `pyproject.toml`
   - Action: Add `minio` marker to pytest configuration
   - Pattern: Follow existing marker format
   - Details:
     ```toml
     "minio: Tests that require MinIO object storage",
     ```

### Phase 2: Basic Operations Tests

**Why**: Validate fundamental CRUD operations work end-to-end with real MinIO.

**Tasks**:

1. **Test upload/download cycle**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload file, download, verify bytes match
   - Pattern: Follow cache `test_set_get_delete_roundtrip` pattern
   - Test: `test_upload_download_cycle`
   - Details:
     ```python
     @pytest.mark.integration
     @pytest.mark.minio
     @pytest.mark.asyncio
     async def test_upload_download_cycle(storage, small_text_file):
         # Upload
         object_key = await storage.upload(
             file_data=small_text_file,
             object_key="test.txt",
             category="attachments"
         )

         # Download
         downloaded = await storage.download(object_key, category="attachments")

         # Verify
         assert downloaded == small_text_file
     ```

2. **Test upload with metadata**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload with custom metadata, verify persistence
   - Test: `test_upload_with_metadata`
   - Details:
     - Upload file with metadata dict
     - Retrieve object metadata (via storage.get_metadata or list_files)
     - Assert metadata preserved

3. **Test delete removes file**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload, delete, verify download fails with ObjectNotFoundError
   - Test: `test_delete_removes_file`
   - Details:
     - Upload file
     - Delete file
     - Attempt download, expect ObjectNotFoundError

4. **Test list files in bucket**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload multiple files, list, verify all returned
   - Test: `test_list_files_in_bucket`
   - Details:
     - Upload 5-10 files to same category
     - List files
     - Assert count matches, keys present

### Phase 3: Bucket Routing Tests

**Why**: Validate category-based bucket routing works correctly.

**Tasks**:

1. **Test attachments → uploads bucket**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload to "attachments" category, verify in "uploads" bucket
   - Test: `test_category_routing_attachments`
   - Details:
     - Upload file with category="attachments"
     - Verify file exists in uploads bucket (via direct MinIO client check or list_files)
     - Download and verify content

2. **Test templates → sales-patterns bucket**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload to "templates" category, verify in "sales-patterns" bucket
   - Test: `test_category_routing_templates`
   - Details:
     - Upload file with category="templates"
     - Verify file in sales-patterns bucket
     - Download and verify content

3. **Test unknown category fails**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Attempt upload to invalid category, expect error
   - Test: `test_category_routing_unknown_fails`
   - Details:
     ```python
     with pytest.raises(BucketNotFoundError):
         await storage.upload(
             file_data=b"test",
             object_key="test.txt",
             category="invalid_category"
         )
     ```

### Phase 4: Presigned URL Tests

**Why**: Validate presigned URL generation and access control.

**Tasks**:

1. **Test presigned URL download**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Generate presigned URL, download via HTTP, verify content
   - Test: `test_presigned_url_download`
   - Details:
     - Upload file to storage
     - Generate presigned URL (expires_in=60)
     - Use httpx to GET URL
     - Verify downloaded bytes match original

2. **Test presigned URL expiration**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Generate URL with short TTL, wait, verify expired
   - Test: `test_presigned_url_expiration`
   - Marker: `@pytest.mark.slow` (requires sleep)
   - Details:
     - Upload file
     - Generate presigned URL with expires_in=2
     - Sleep 3 seconds
     - Attempt download, expect 403 Forbidden

3. **Test presigned URL custom headers**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Generate URL with Content-Disposition, verify header
   - Test: `test_presigned_url_custom_headers`
   - Details:
     - Upload file
     - Generate presigned URL with content_disposition="attachment; filename=test.pdf"
     - Download via HTTP
     - Assert Content-Disposition header present

### Phase 5: File Listing Tests

**Why**: Validate file listing with prefix filtering and pagination.

**Tasks**:

1. **Test list with prefix filtering**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload to multiple prefixes, list by prefix, verify filtered
   - Test: `test_list_files_with_prefix`
   - Details:
     - Upload files to `category/folder1/file.txt`, `category/folder2/file.txt`
     - List with prefix="folder1/"
     - Assert only folder1 files returned

2. **Test list with pagination**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload >1000 files, list all, verify pagination
   - Test: `test_list_files_pagination`
   - Marker: `@pytest.mark.slow` (uploads many files)
   - Details:
     - Upload 1500 small files
     - List files with max_keys=1000, get continuation token
     - List again with continuation token
     - Assert total files = 1500

3. **Test list empty bucket**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: List from empty category, verify empty list
   - Test: `test_list_empty_bucket`
   - Details:
     - List files from unused category
     - Assert result is empty list

### Phase 6: Error Handling Tests

**Why**: Validate proper error handling for common failure scenarios.

**Tasks**:

1. **Test download nonexistent file**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Attempt download of missing file, expect ObjectNotFoundError
   - Test: `test_download_nonexistent_file`
   - Details:
     ```python
     with pytest.raises(ObjectNotFoundError):
         await storage.download("missing.txt", category="attachments")
     ```

2. **Test upload to nonexistent bucket**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload to unmapped category, expect BucketNotFoundError
   - Test: `test_upload_to_nonexistent_bucket`
   - Details:
     - Attempt upload with category that has no bucket mapping
     - Assert BucketNotFoundError raised

3. **Test network failure retry** (optional, advanced)
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Simulate network error, verify retry logic
   - Test: `test_network_failure_retry`
   - Marker: `@pytest.mark.slow`
   - Details:
     - Mock aioboto3 to raise ClientError once, then succeed
     - Verify operation retries and succeeds
     - Assert retry count > 1

### Phase 7: Context Manager Tests

**Why**: Validate async context manager cleanup and resource management.

**Tasks**:

1. **Test context manager cleanup**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Use storage in context, verify cleanup on exit
   - Test: `test_context_manager_cleanup`
   - Details:
     ```python
     async with get_storage() as storage:
         await storage.upload(...)
         # Verify operations work

     # Verify resources cleaned up (connection closed)
     # May need to check internal state or mock
     ```

2. **Test multiple contexts**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Create multiple concurrent contexts, verify isolation
   - Test: `test_multiple_contexts`
   - Details:
     - Create two async contexts simultaneously
     - Perform different operations in each
     - Verify no interference

### Phase 8: Performance Benchmarks (Optional)

**Why**: Document baseline performance for future optimization.

**Tasks**:

1. **Test upload performance**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload 100 files, measure time
   - Test: `test_upload_performance`
   - Marker: `@pytest.mark.benchmark`
   - Details:
     - Use pytest-benchmark fixture
     - Upload 100 small files
     - Assert average time < threshold

2. **Test download performance**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Download 100 files, measure time
   - Test: `test_download_performance`
   - Marker: `@pytest.mark.benchmark`

3. **Test concurrent uploads**
   - File: `pattern_stack/__tests__/atoms/storage/test_integration.py`
   - Action: Upload 10 files concurrently, verify all succeed
   - Test: `test_concurrent_uploads`
   - Details:
     - Use asyncio.gather to upload 10 files simultaneously
     - Verify all uploads succeed
     - Assert no data corruption

## Detailed Task Breakdown

### Task 1: Create conftest.py with MinIO fixtures

**File**: `pattern_stack/__tests__/atoms/storage/conftest.py`

**Action**: Create fixtures for MinIO URL, storage configuration, and test data

**Implementation Guidance**:
```python
"""Fixtures for storage integration tests."""

import os
from typing import Generator
import pytest

# Check if running against real MinIO
MINIO_URL = os.getenv("MINIO_URL", "http://localhost:9000")
MINIO_ACCESS_KEY = os.getenv("MINIO_ACCESS_KEY", "minioadmin")
MINIO_SECRET_KEY = os.getenv("MINIO_SECRET_KEY", "minioadmin")

@pytest.fixture(scope="session")
def minio_url() -> str:
    """Get MinIO URL for testing."""
    return MINIO_URL

@pytest.fixture(scope="session")
def minio_credentials() -> dict[str, str]:
    """Get MinIO credentials."""
    return {
        "access_key": MINIO_ACCESS_KEY,
        "secret_key": MINIO_SECRET_KEY,
    }

@pytest.fixture(autouse=True)
def configure_storage_for_minio(minio_url: str, minio_credentials: dict) -> Generator:
    """Auto-configure storage to use MinIO for all tests."""
    # Set environment variables
    os.environ["STORAGE_BACKEND"] = "s3"
    os.environ["S3_ENDPOINT_URL"] = minio_url
    os.environ["AWS_ACCESS_KEY_ID"] = minio_credentials["access_key"]
    os.environ["AWS_SECRET_ACCESS_KEY"] = minio_credentials["secret_key"]

    # Clear settings cache to pick up new env vars
    from pattern_stack.atoms.config.settings import get_settings
    get_settings.cache_clear()

    # Reset storage factory
    from pattern_stack.atoms.storage.factory import reset_storage
    reset_storage()

    yield

    # Cleanup
    reset_storage()

@pytest.fixture
def small_text_file() -> bytes:
    """Generate small text file for testing."""
    return b"Hello from Pattern Stack storage tests!\n" * 10

@pytest.fixture
def medium_binary_file() -> bytes:
    """Generate medium binary file (~1MB)."""
    return os.urandom(1024 * 1024)

@pytest.fixture
def sample_metadata() -> dict[str, str]:
    """Generate sample metadata."""
    return {
        "content-type": "text/plain",
        "author": "test-suite",
        "tags": "test,integration",
    }
```

**Reference**: `pattern_stack/__tests__/atoms/cache/test_redis_backend.py:28-57`

**Tests**: This is a fixture file, tested implicitly by integration tests

### Task 2: Create integration test file structure

**File**: `pattern_stack/__tests__/atoms/storage/test_integration.py`

**Action**: Create test file with proper imports and class structure

**Implementation Guidance**:
```python
"""Integration tests for storage subsystem with real MinIO.

These tests require MinIO to be running:
  make services-up

Mark: integration, minio
"""

from __future__ import annotations

import asyncio
from time import sleep

import httpx
import pytest

from pattern_stack.atoms.storage import get_storage, reset_storage
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ObjectNotFoundError,
)


@pytest.mark.integration
@pytest.mark.minio
class TestBasicOperations:
    """Test basic upload/download/delete operations."""

    @pytest.mark.asyncio
    async def test_upload_download_cycle(self, small_text_file):
        """Upload file, download, verify bytes match."""
        storage = get_storage()

        # Upload
        object_key = f"test/{uuid4()}.txt"
        result_key = await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Download
        downloaded = await storage.download(result_key, category="attachments")

        # Verify
        assert downloaded == small_text_file

    # Additional tests...
```

**Reference**: `pattern_stack/__tests__/integration/test_event_auto_config_integration.py:46-73`

**Tests**: Each test method validates one aspect of storage operations

### Task 3: Implement basic operations tests

**File**: `pattern_stack/__tests__/atoms/storage/test_integration.py`

**Action**: Add tests for upload, download, delete, list

**Implementation Guidance**:
- Use `@pytest.mark.asyncio` for all async tests
- Generate unique object keys using `uuid4()` to avoid conflicts
- Clean up uploaded files after each test (in fixture or explicit delete)
- Use descriptive assertions with helpful error messages

**Reference**: `pattern_stack/__tests__/atoms/cache/test_redis_backend.py:59-71`

**Tests**:
- `test_upload_download_cycle`: Verifies bytes integrity
- `test_upload_with_metadata`: Verifies metadata persistence
- `test_delete_removes_file`: Verifies deletion
- `test_list_files_in_bucket`: Verifies listing

### Task 4: Implement bucket routing tests

**File**: `pattern_stack/__tests__/atoms/storage/test_integration.py`

**Action**: Add test class for bucket routing validation

**Implementation Guidance**:
```python
@pytest.mark.integration
@pytest.mark.minio
class TestBucketRouting:
    """Test category-based bucket routing."""

    @pytest.mark.asyncio
    async def test_category_routing_attachments(self, small_text_file):
        """Verify attachments → uploads bucket routing."""
        storage = get_storage()

        object_key = f"attachments/{uuid4()}.txt"
        await storage.upload(
            file_data=small_text_file,
            object_key=object_key,
            category="attachments",
        )

        # Verify file exists and can be downloaded
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == small_text_file
```

**Reference**: Storage subsystem bucket routing design from BE-158

**Tests**:
- `test_category_routing_attachments`
- `test_category_routing_templates`
- `test_category_routing_unknown_fails`

### Task 5: Implement presigned URL tests

**File**: `pattern_stack/__tests__/atoms/storage/test_integration.py`

**Action**: Add test class for presigned URL functionality

**Implementation Guidance**:
```python
@pytest.mark.integration
@pytest.mark.minio
class TestPresignedURLs:
    """Test presigned URL generation and access."""

    @pytest.mark.asyncio
    async def test_presigned_url_download(self, small_text_file):
        """Generate presigned URL and download via HTTP."""
        storage = get_storage()

        # Upload
        object_key = f"test/{uuid4()}.txt"
        await storage.upload(small_text_file, object_key, category="attachments")

        # Generate presigned URL
        url = await storage.get_presigned_url(
            object_key, category="attachments", expires_in=60
        )

        # Download via HTTP
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            assert response.status_code == 200
            assert response.content == small_text_file
```

**Reference**: BE-157 presigned URL implementation

**Tests**:
- `test_presigned_url_download`
- `test_presigned_url_expiration` (marked `@pytest.mark.slow`)
- `test_presigned_url_custom_headers`

### Task 6: Implement error handling tests

**File**: `pattern_stack/__tests__/atoms/storage/test_integration.py`

**Action**: Add test class for error scenarios

**Implementation Guidance**:
```python
@pytest.mark.integration
@pytest.mark.minio
class TestErrorHandling:
    """Test error handling for common failure scenarios."""

    @pytest.mark.asyncio
    async def test_download_nonexistent_file(self):
        """Downloading missing file raises ObjectNotFoundError."""
        storage = get_storage()

        with pytest.raises(ObjectNotFoundError):
            await storage.download("nonexistent.txt", category="attachments")
```

**Reference**: Custom exceptions from `atoms/storage/exceptions.py`

**Tests**:
- `test_download_nonexistent_file`
- `test_upload_to_nonexistent_bucket`
- `test_network_failure_retry` (optional)

### Task 7: Update MinIO init script

**File**: `docker/minio/init.sh`

**Action**: Add sales-patterns bucket creation

**Implementation Guidance**:
```bash
# Add after line 28 (after test-data bucket)
mc mb local/sales-patterns --ignore-existing
```

**Reference**: `docker/minio/init.sh:24-28`

**Tests**: Verified by bucket routing tests

### Task 8: Add pytest marker

**File**: `pyproject.toml`

**Action**: Add minio marker to markers list

**Implementation Guidance**:
```toml
# Add to markers array (around line 109)
"minio: Tests that require MinIO object storage",
```

**Reference**: `pyproject.toml:99-110`

**Tests**: Verified by pytest --markers output

## File Changes

### Files to Create

#### `pattern_stack/__tests__/atoms/storage/conftest.py`
**Why**: Provide fixtures for MinIO configuration and test data

**Structure**:
```python
# Imports
import os, pytest
from typing import Generator

# MinIO connection fixtures
@pytest.fixture(scope="session")
def minio_url() -> str: ...

@pytest.fixture
def configure_storage_for_minio(): ...

# Test data fixtures
@pytest.fixture
def small_text_file() -> bytes: ...

@pytest.fixture
def medium_binary_file() -> bytes: ...

@pytest.fixture
def sample_metadata() -> dict: ...
```

**Lines**: ~100
**Complexity**: Low
**Pattern**: Based on `test_redis_backend.py` fixtures

#### `pattern_stack/__tests__/atoms/storage/test_integration.py`
**Why**: Main integration test file for storage subsystem

**Structure**:
```python
# Imports and setup

@pytest.mark.integration
@pytest.mark.minio
class TestBasicOperations:
    # test_upload_download_cycle
    # test_upload_with_metadata
    # test_delete_removes_file
    # test_list_files_in_bucket

class TestBucketRouting:
    # test_category_routing_attachments
    # test_category_routing_templates
    # test_category_routing_unknown_fails

class TestPresignedURLs:
    # test_presigned_url_download
    # test_presigned_url_expiration
    # test_presigned_url_custom_headers

class TestFileListng:
    # test_list_files_with_prefix
    # test_list_files_pagination
    # test_list_empty_bucket

class TestErrorHandling:
    # test_download_nonexistent_file
    # test_upload_to_nonexistent_bucket
    # test_network_failure_retry (optional)

class TestContextManager:
    # test_context_manager_cleanup
    # test_multiple_contexts

class TestPerformance:
    # test_upload_performance
    # test_download_performance
    # test_concurrent_uploads
```

**Lines**: ~400-500
**Complexity**: Medium
**Pattern**: Based on `test_event_auto_config_integration.py`

#### `pattern_stack/__tests__/atoms/storage/__init__.py`
**Why**: Make storage tests a proper package

**Structure**:
```python
"""Storage subsystem tests."""
```

**Lines**: 1
**Complexity**: Low

### Files to Modify

#### `docker/minio/init.sh`
**Why**: Add sales-patterns bucket for template category

**Changes**:
- Add `mc mb local/sales-patterns --ignore-existing` after line 28

**Lines affected**: ~1
**Complexity**: Low

#### `pyproject.toml`
**Why**: Add minio pytest marker

**Changes**:
- Add `"minio: Tests that require MinIO object storage",` to markers array

**Lines affected**: ~1
**Complexity**: Low

## Testing Strategy

### Test Organization

**File Structure**:
```
pattern_stack/__tests__/atoms/storage/
├── __init__.py
├── conftest.py                    # Fixtures
└── test_integration.py            # Integration tests
```

**Test Classes**:
1. `TestBasicOperations`: CRUD operations
2. `TestBucketRouting`: Category → bucket mapping
3. `TestPresignedURLs`: URL generation and access
4. `TestFileListing`: List operations and pagination
5. `TestErrorHandling`: Exception scenarios
6. `TestContextManager`: Resource cleanup
7. `TestPerformance`: Benchmarks (optional)

### Integration Tests

**Prerequisites**:
- MinIO service running (`make services-up`)
- Storage subsystem implemented (BE-155 to BE-159)
- Buckets created (uploads, sales-patterns, test-data)

**Test Cases** (Total: ~20-25 tests):

1. **test_upload_download_cycle**
   - Setup: Create small text file
   - Action: Upload → Download
   - Assert: Downloaded bytes == original bytes

2. **test_upload_with_metadata**
   - Setup: Create file and metadata dict
   - Action: Upload with metadata
   - Assert: Metadata persisted and retrievable

3. **test_delete_removes_file**
   - Setup: Upload file
   - Action: Delete file
   - Assert: Download raises ObjectNotFoundError

4. **test_list_files_in_bucket**
   - Setup: Upload 5 files
   - Action: List files in category
   - Assert: All 5 files present in results

5. **test_category_routing_attachments**
   - Setup: Create file
   - Action: Upload to "attachments" category
   - Assert: File accessible from uploads bucket

6. **test_category_routing_templates**
   - Setup: Create file
   - Action: Upload to "templates" category
   - Assert: File accessible from sales-patterns bucket

7. **test_category_routing_unknown_fails**
   - Setup: Create file
   - Action: Upload to "unknown" category
   - Assert: BucketNotFoundError raised

8. **test_presigned_url_download**
   - Setup: Upload file
   - Action: Generate presigned URL, download via HTTP
   - Assert: Downloaded content matches original

9. **test_presigned_url_expiration**
   - Setup: Upload file
   - Action: Generate URL with 2s TTL, wait 3s, download
   - Assert: HTTP 403 Forbidden

10. **test_presigned_url_custom_headers**
    - Setup: Upload file
    - Action: Generate URL with Content-Disposition
    - Assert: Header present in HTTP response

11. **test_list_files_with_prefix**
    - Setup: Upload files to folder1/ and folder2/
    - Action: List with prefix="folder1/"
    - Assert: Only folder1 files returned

12. **test_list_files_pagination**
    - Setup: Upload 1500 files
    - Action: List all files with pagination
    - Assert: Total count = 1500

13. **test_list_empty_bucket**
    - Setup: None (use fresh category)
    - Action: List files
    - Assert: Empty list returned

14. **test_download_nonexistent_file**
    - Setup: None
    - Action: Download missing file
    - Assert: ObjectNotFoundError raised

15. **test_upload_to_nonexistent_bucket**
    - Setup: Create file
    - Action: Upload to unmapped category
    - Assert: BucketNotFoundError raised

16. **test_context_manager_cleanup**
    - Setup: None
    - Action: Use storage in async with block
    - Assert: Resources cleaned up on exit

17. **test_multiple_contexts**
    - Setup: None
    - Action: Create 2 concurrent contexts
    - Assert: Operations isolated

18. **test_upload_performance** (benchmark)
    - Setup: Generate 100 files
    - Action: Upload all files
    - Assert: Average time < threshold

19. **test_download_performance** (benchmark)
    - Setup: Upload 100 files
    - Action: Download all files
    - Assert: Average time < threshold

20. **test_concurrent_uploads**
    - Setup: Generate 10 files
    - Action: Upload simultaneously with asyncio.gather
    - Assert: All uploads succeed

### Edge Cases

1. **Empty file upload**
   - Scenario: Upload 0-byte file
   - Expected: Success (valid S3 operation)
   - Test: Verify empty file downloadable

2. **Very large file** (optional, slow)
   - Scenario: Upload >100MB file
   - Expected: Success with multipart upload
   - Test: Verify integrity after download

3. **Invalid object key**
   - Scenario: Object key with illegal characters
   - Expected: Validation error or sanitization
   - Test: Verify error or sanitized key

4. **Duplicate object key**
   - Scenario: Upload to same key twice
   - Expected: Overwrite previous version
   - Test: Verify latest content retrieved

5. **Network timeout**
   - Scenario: Extremely slow upload/download
   - Expected: Timeout with clear error
   - Test: Mock slow response, verify timeout

## Dependencies

### Existing Dependencies Used
- `pytest>=7.4.0`: Test framework
- `pytest-asyncio>=0.21.0`: Async test support
- `pytest-cov>=4.1.0`: Coverage reporting
- `pytest-benchmark>=4.0.0`: Performance benchmarks
- `httpx>=0.24.0`: HTTP client for presigned URL tests

### New Dependencies Needed
None - all required dependencies already in pyproject.toml

### Storage Subsystem Dependencies (from other issues)
The integration tests depend on these components being implemented first:

From **BE-155** (Foundation):
- `pattern_stack.atoms.storage.base.StorageBase`: ABC defining contract
- `pattern_stack.atoms.storage.exceptions`: Custom exception classes
- `pattern_stack.atoms.storage.types`: Type definitions

From **BE-156** (S3 Backend):
- `pattern_stack.atoms.storage.backends.s3.S3Storage`: MinIO/S3 implementation
- `aioboto3` package for async S3 operations

From **BE-157** (Presigned URLs):
- `StorageBase.get_presigned_url()`: Generate presigned URLs
- Support for custom headers (Content-Disposition)

From **BE-158** (Factory & Routing):
- `pattern_stack.atoms.storage.factory.get_storage()`: Factory singleton
- `pattern_stack.atoms.storage.factory.reset_storage()`: Reset for tests
- Bucket routing configuration (category → bucket mapping)

From **BE-159** (Public API):
- `pattern_stack.atoms.storage` public exports
- Convenience functions (storage_upload, storage_download, etc.)

## Validation Commands

Execute these commands to validate implementation:

```bash
# Start MinIO service
make services-up

# Wait for services to be healthy
make services-wait

# Run storage integration tests only
uv run pytest pattern_stack/__tests__/atoms/storage/test_integration.py -v

# Run all integration tests including storage
make test-integration

# Run with coverage
uv run pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack.atoms.storage --cov-report=term

# Run specific test class
uv run pytest pattern_stack/__tests__/atoms/storage/test_integration.py::TestBasicOperations -v

# Run all MinIO-marked tests
uv run pytest -m minio -v

# Run benchmarks
uv run pytest -m benchmark --benchmark-only

# Check test markers
uv run pytest --markers | grep minio

# Lint and type-check
make lint
make typecheck
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **MinIO Must Be Running**: Tests will fail if MinIO service not started
   - Solution: Document prerequisite, add health check in conftest

2. **Bucket Creation Timing**: Buckets must exist before tests run
   - Solution: Rely on docker/minio/init.sh, or create in session fixture

3. **Test Isolation**: Concurrent tests may conflict on same object keys
   - Solution: Use `uuid4()` for unique keys, or namespace by test function

4. **Async Context Managers**: Must use `async with` correctly
   - Solution: Follow cache subsystem pattern exactly

5. **Cleanup**: Uploaded test files accumulate in MinIO
   - Solution: Either delete in teardown, or rely on test-data bucket lifecycle (7 days)

6. **Settings Cache**: Must clear settings cache when changing env vars
   - Solution: Call `get_settings.cache_clear()` in autouse fixture

7. **Factory Singleton**: Factory caches first instance, won't pick up config changes
   - Solution: Call `reset_storage()` in autouse fixture

8. **Large File Tests**: Can slow down test suite significantly
   - Solution: Mark with `@pytest.mark.slow`, skip in fast test runs

9. **Presigned URL Expiration**: Time-based tests can be flaky
   - Solution: Use generous timeouts (2s TTL + 3s wait), mark slow

10. **HTTP Client**: Need httpx for presigned URL tests
    - Solution: Already in dependencies, use `httpx.AsyncClient`

### Performance Considerations

1. **Parallel Test Execution**: MinIO can handle concurrent uploads
   - Use unique keys to avoid conflicts
   - Consider pytest-xdist for parallelization

2. **Test Data Size**: Large files increase test runtime
   - Use small files for most tests (1KB-1MB)
   - Reserve large files (10MB+) for specific tests, mark slow

3. **Pagination Tests**: Uploading 1500 files takes time
   - Mark as slow: `@pytest.mark.slow`
   - Skip in fast test runs: `make test-fast`

4. **Session Fixtures**: Reuse MinIO connection across tests
   - Use `scope="session"` for minio_url fixture
   - Reset storage factory per function for isolation

### Security Considerations

1. **Credentials in Tests**: Use test credentials only (minioadmin)
   - Never commit production credentials
   - Document in .env.example

2. **Presigned URL Scope**: Ensure URLs expire appropriately
   - Test expiration to prevent indefinite access
   - Use Content-Disposition to prevent XSS

3. **Bucket Permissions**: Test bucket policies if implemented
   - Verify uploads restricted to correct buckets
   - Verify downloads require auth or presigned URLs

### Future Enhancements

1. **Testcontainers for MinIO**: Better CI isolation
   - Add `testcontainers[minio]` dependency
   - Create MinIO container fixture similar to PostgreSQL

2. **Multi-Backend Testing**: Test with AWS S3, not just MinIO
   - Add S3 integration tests (separate marker)
   - Use real AWS S3 in staging environment

3. **Metadata Search**: Test querying files by metadata
   - Requires storage subsystem support for metadata search
   - Add tests for tag-based filtering

4. **Versioning**: Test S3 object versioning if enabled
   - Upload same key multiple times
   - Retrieve specific version

5. **Lifecycle Policies**: Test bucket lifecycle rules
   - Verify old files auto-deleted
   - Test transition to cold storage

## References

### Code References
- `pattern_stack/atoms/cache/base.py:19-101` - ABC pattern for infrastructure subsystem
- `pattern_stack/atoms/cache/factory.py:23-65` - Factory singleton pattern
- `pattern_stack/__tests__/atoms/cache/test_redis_backend.py` - External service integration testing
- `pattern_stack/__tests__/integration/test_event_auto_config_integration.py:46-80` - Integration test structure
- `pattern_stack/testing/fixtures/database.py:30-65` - Testcontainers pattern
- `docker-compose.yml:41-77` - MinIO service configuration
- `docker/minio/init.sh` - Bucket initialization script

### Documentation
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Infrastructure subsystem pattern
- `CLAUDE.md:31-45` - Testing commands and markers
- `pyproject.toml:83-110` - Pytest configuration and markers
- Issue BE-154 - Parent epic with architecture decisions
- Issue BE-155 - Storage foundation (dependency)
- Issue BE-156 - S3 backend implementation (dependency)
- Issue BE-157 - Presigned URLs (dependency)
- Issue BE-158 - Factory and bucket routing (dependency)
- Issue BE-159 - Public API (dependency)

## Estimated Effort

**Size**: Medium (3-4 hours)

**Breakdown**:
- Fixtures and conftest: 30 minutes
- Basic operations tests: 45 minutes
- Bucket routing tests: 30 minutes
- Presigned URL tests: 45 minutes
- File listing tests: 30 minutes
- Error handling tests: 30 minutes
- Context manager tests: 30 minutes
- Performance benchmarks: 30 minutes (optional)
- Documentation and cleanup: 30 minutes

**Prerequisites**: BE-155, BE-156, BE-157, BE-158, BE-159 must be completed first (estimated 8-12 hours total for those issues)

**Confidence**: High - clear pattern established by cache subsystem

## Dependencies and Sequencing

### Must Complete First
1. BE-155: Storage foundation and configuration
2. BE-156: S3 backend implementation
3. BE-157: Presigned URLs implementation
4. BE-158: Factory pattern and bucket routing
5. BE-159: Public API integration

### Can Work In Parallel
- None (integration tests are final validation)

### Blocks
- Production deployment of storage subsystem
- Documentation finalization
- Performance optimization

## Ready for Implementation

This spec is complete and ready for the `/implement` workflow **after** BE-155 through BE-159 are completed.

**Next Steps**:
1. Complete prerequisite issues (BE-155 to BE-159)
2. Start MinIO service: `make services-up`
3. Implement integration tests following this spec
4. Run validation: `make test-integration`
5. Achieve >90% coverage on integration paths

**Implementation Command** (after prerequisites):
```bash
/implement BE-160
```
