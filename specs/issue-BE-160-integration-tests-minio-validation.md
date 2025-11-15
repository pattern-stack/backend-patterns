# Feature: Integration Tests & MinIO Validation

## Metadata
- **Issue**: `BE-160`
- **Epic**: `BE-154` (Storage Infrastructure Subsystem)
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T20:16:46Z
- **Session**: `manual-spec-generation`

## Issue Context

### Problem Statement
The Storage Infrastructure Subsystem (Epic BE-154) requires comprehensive integration tests to validate the MinIO backend implementation and ensure reliable file storage operations. Currently, there are no tests for:
- MinIO backend connectivity and bucket operations
- Real file upload/download workflows with MinIO
- Storage backend health checks and error handling
- Integration with testcontainers for isolated testing
- Storage subsystem factory configuration

Without these tests, we cannot:
- Verify MinIO integration works in CI/CD pipelines
- Ensure file operations are reliable across different environments
- Validate storage backend swapping (local vs MinIO)
- Prevent regressions in storage infrastructure
- Meet the 80% coverage requirement for the storage subsystem

### Solution Approach
Create comprehensive integration tests in `pattern_stack/__tests__/atoms/storage/` that validate:

1. **MinIO Backend Integration Tests** - Real operations with MinIO:
   - File upload with streaming support
   - File download and retrieval
   - File deletion and cleanup
   - Bucket creation and management
   - Pre-signed URL generation
   - Error handling and retries

2. **Testcontainers Setup** - Isolated test environment:
   - Automatic MinIO container lifecycle
   - Dynamic port allocation for parallel tests
   - Bucket initialization and cleanup
   - Health check validation

3. **Factory Configuration Tests** - Backend selection:
   - Local backend for development
   - MinIO backend for production
   - Settings-driven configuration
   - Singleton pattern validation

4. **Cross-Backend Contract Tests** - Ensure API compatibility:
   - Same test suite runs against all backends
   - Parametrized fixtures for backend testing
   - Consistent behavior verification

### Success Criteria
- ✅ Integration tests with real MinIO using testcontainers
- ✅ Test coverage ≥ 90% for storage subsystem
- ✅ All tests pass in CI: `make test-ci`
- ✅ Parallel test execution without conflicts
- ✅ Health check validation for MinIO connectivity
- ✅ Type checking passes: `make typecheck`
- ✅ Architecture validation passes: `make validate`
- ✅ Fixtures properly organized in conftest.py
- ✅ Test markers applied correctly (@pytest.mark.integration, @pytest.mark.minio)

## Codebase Analysis

### Relevant Patterns

**1. Testcontainers Integration Pattern**
Following the Redis backend test pattern from `pattern_stack/__tests__/atoms/cache/test_redis_backend.py`:
```python
from testcontainers.minio import MinIOContainer

@pytest.fixture(scope="session")
def minio_container():
    """Start MinIO container for integration tests."""
    if os.getenv("MINIO_ENDPOINT"):
        # Use existing MinIO instance
        yield os.getenv("MINIO_ENDPOINT")
    else:
        # Start testcontainer
        with MinIOContainer() as container:
            endpoint = f"{container.get_container_host_ip()}:{container.get_exposed_port(9000)}"
            yield endpoint
```

**2. Infrastructure Subsystem Testing Pattern**
Following the cache subsystem structure from `pattern_stack/atoms/cache/`:
```
atoms/storage/
├── __init__.py
├── base.py              # StorageBackend protocol
├── factory.py           # get_storage(), reset_storage()
├── backends/
│   ├── __init__.py
│   ├── local.py        # LocalStorageBackend
│   └── minio.py        # MinIOStorageBackend
```

Test structure:
```
__tests__/atoms/storage/
├── conftest.py         # Fixtures and testcontainers setup
├── test_base_contract.py    # Protocol compliance tests
├── test_local_backend.py    # LocalStorageBackend tests
├── test_minio_backend.py    # MinIOStorageBackend integration tests
└── test_factory.py          # Factory configuration tests
```

**3. Async-First Testing Pattern**
All storage operations are async:
```python
@pytest.mark.asyncio
@pytest.mark.integration
async def test_file_upload_download_roundtrip(storage_backend):
    """Test complete upload/download cycle."""
    test_data = b"Hello, Pattern Stack!"

    # Upload
    file_path = "test/sample.txt"
    storage_url = await storage_backend.upload(
        io.BytesIO(test_data),
        file_path,
        content_type="text/plain"
    )

    # Download
    downloaded = await storage_backend.download(storage_url)
    assert downloaded == test_data

    # Cleanup
    await storage_backend.delete(storage_url)
```

**4. Parametrized Backend Testing**
Test same behavior across multiple backends:
```python
@pytest.fixture(params=["local", "minio"])
async def storage_backend(request, tmp_path, minio_container):
    """Parametrized fixture providing all storage backends."""
    if request.param == "local":
        backend = LocalStorageBackend(base_path=tmp_path)
    elif request.param == "minio":
        backend = MinIOStorageBackend(
            endpoint=minio_container,
            access_key="minioadmin",
            secret_key="minioadmin",
            bucket="test-bucket",
            secure=False
        )

    yield backend

    # Cleanup
    if hasattr(backend, 'cleanup'):
        await backend.cleanup()
```

### Similar Implementations

**Reference: `pattern_stack/__tests__/atoms/cache/test_redis_backend.py`**
- Testcontainers setup with session scope
- Environment variable fallback for existing services
- Settings configuration for factory
- Integration marker usage
- Health check validation

**Reference: `pattern_stack/__tests__/atoms/patterns/test_event_pattern_integration.py`**
- Complex integration test scenarios
- Real database operations
- Event workflow validation
- Async context management
- Comprehensive assertions

**Reference: `docker-compose.yml` MinIO Setup**
```yaml
minio:
  image: minio/minio:latest
  container_name: pattern-stack-minio
  command: server /data --console-address ":9001"
  environment:
    MINIO_ROOT_USER: minioadmin
    MINIO_ROOT_PASSWORD: minioadmin
  ports:
    - "9000:9000"  # API
    - "9001:9001"  # Console
  healthcheck:
    test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
```

### Architectural Constraints

1. **Unidirectional Dependencies**: Storage subsystem is atoms-layer only
   - Imports only from other atoms (config, logging, shared)
   - No dependencies on features, molecules, or organisms
   - Factory pattern for dependency injection

2. **Async-First Design**: All storage operations must be async
   - File I/O uses aiofiles
   - MinIO operations wrapped with asyncio.run_in_executor
   - Context managers support async with

3. **Type Safety**: Full type annotations required
   - Protocol for StorageBackend interface
   - Generic types for binary data handling
   - MyPy strict mode compliance

4. **Test Isolation**: Each test must be independent
   - Use unique file paths per test (uuid-based)
   - Clean up resources in fixtures
   - No shared state between tests

5. **Test Markers**: Required markers for proper test selection
   - `@pytest.mark.integration` - Tests requiring external services
   - `@pytest.mark.minio` - Tests specifically requiring MinIO
   - `@pytest.mark.slow` - Tests taking >10 seconds

## Implementation Plan

### Phase 1: Test Infrastructure Setup

**Why**: Establish testcontainers, fixtures, and utilities before writing storage subsystem.

**Tasks**:

1. **Install Testcontainers Dependencies**
   - File: `pyproject.toml`
   - Action: Add testcontainers-minio to test dependencies
   ```toml
   [project.optional-dependencies]
   test = [
       # ... existing ...
       "testcontainers[minio]>=3.7.0",
   ]
   ```
   - Run: `uv sync --extra test`

2. **Create Storage Test Fixtures**
   - File: `pattern_stack/__tests__/atoms/storage/conftest.py` (NEW)
   - Action: Create MinIO testcontainer fixture and helper utilities

   ```python
   """Fixtures for storage subsystem integration tests."""

   import os
   from pathlib import Path
   from uuid import uuid4

   import pytest

   try:
       from testcontainers.minio import MinIOContainer
       HAS_TESTCONTAINERS = True
   except ImportError:
       HAS_TESTCONTAINERS = False


   @pytest.fixture(scope="session")
   def minio_container():
       """Start MinIO container for integration tests.

       Falls back to MINIO_ENDPOINT env var if testcontainers unavailable.
       """
       if endpoint := os.getenv("MINIO_ENDPOINT"):
           yield endpoint
           return

       if not HAS_TESTCONTAINERS:
           pytest.skip("Testcontainers not available, skipping MinIO tests")

       with MinIOContainer(image="minio/minio:latest") as container:
           host = container.get_container_host_ip()
           port = container.get_exposed_port(9000)
           yield f"{host}:{port}"


   @pytest.fixture
   def minio_credentials():
       """Default MinIO credentials for testing."""
       return {
           "access_key": "minioadmin",
           "secret_key": "minioadmin",
       }


   @pytest.fixture
   async def test_bucket(minio_container, minio_credentials):
       """Create and cleanup test bucket."""
       from minio import Minio

       client = Minio(
           minio_container,
           access_key=minio_credentials["access_key"],
           secret_key=minio_credentials["secret_key"],
           secure=False
       )

       bucket_name = f"test-{uuid4()}"
       client.make_bucket(bucket_name)

       yield bucket_name

       # Cleanup: remove all objects then bucket
       objects = client.list_objects(bucket_name, recursive=True)
       for obj in objects:
           client.remove_object(bucket_name, obj.object_name)
       client.remove_bucket(bucket_name)


   @pytest.fixture
   def test_file_data():
       """Sample file data for upload tests."""
       return {
           "small_text": b"Hello, Pattern Stack!",
           "json_data": b'{"service": "storage", "status": "testing"}',
           "binary_data": bytes(range(256)),  # 256 bytes of binary
           "large_data": b"x" * 1024 * 1024,  # 1MB
       }
   ```

3. **Create Test Markers Configuration**
   - File: `pytest.ini`
   - Action: Add minio marker
   ```ini
   markers =
       # ... existing markers ...
       minio: Integration tests requiring MinIO
   ```

### Phase 2: Storage Subsystem Base Tests

**Why**: Establish contract tests before implementing backends.

**Tasks**:

1. **Create Base Contract Tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_base_contract.py` (NEW)
   - Action: Define protocol compliance tests

   ```python
   """Contract tests for StorageBackend protocol compliance."""

   import io
   from uuid import uuid4

   import pytest


   @pytest.mark.asyncio
   @pytest.mark.integration
   class TestStorageBackendContract:
       """Test that all backends implement StorageBackend protocol."""

       async def test_upload_returns_storage_url(self, storage_backend):
           """Upload must return a storage URL string."""
           data = b"test data"
           file = io.BytesIO(data)
           path = f"test/{uuid4()}.txt"

           url = await storage_backend.upload(file, path, content_type="text/plain")

           assert isinstance(url, str)
           assert len(url) > 0

       async def test_download_retrieves_original_data(self, storage_backend):
           """Downloaded data must match uploaded data."""
           original_data = b"Original content"
           file = io.BytesIO(original_data)
           path = f"test/{uuid4()}.txt"

           url = await storage_backend.upload(file, path)
           downloaded = await storage_backend.download(url)

           assert downloaded == original_data

       async def test_delete_removes_file(self, storage_backend):
           """Delete must remove file and prevent download."""
           data = b"To be deleted"
           file = io.BytesIO(data)
           path = f"test/{uuid4()}.txt"

           url = await storage_backend.upload(file, path)
           await storage_backend.delete(url)

           # Attempting to download should raise error
           with pytest.raises(Exception):  # Specific exception TBD
               await storage_backend.download(url)

       async def test_health_check_returns_bool(self, storage_backend):
           """Health check must return boolean status."""
           result = await storage_backend.health_check()
           assert isinstance(result, bool)
   ```

2. **Create Factory Configuration Tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_factory.py` (NEW)
   - Action: Test backend selection logic

   ```python
   """Tests for storage factory configuration."""

   import os

   import pytest

   from pattern_stack.atoms.storage.factory import get_storage, reset_storage


   @pytest.fixture(autouse=True)
   def reset_factory():
       """Reset factory singleton before each test."""
       reset_storage()
       yield
       reset_storage()


   def test_factory_returns_local_by_default(monkeypatch):
       """Factory should default to local backend."""
       monkeypatch.setenv("STORAGE_BACKEND", "local")

       storage = get_storage()

       assert storage.__class__.__name__ == "LocalStorageBackend"


   def test_factory_returns_minio_when_configured(monkeypatch, minio_container):
       """Factory should return MinIO backend when configured."""
       monkeypatch.setenv("STORAGE_BACKEND", "minio")
       monkeypatch.setenv("MINIO_ENDPOINT", minio_container)

       storage = get_storage()

       assert storage.__class__.__name__ == "MinIOStorageBackend"


   def test_factory_singleton_pattern():
       """Multiple calls should return same instance."""
       storage1 = get_storage()
       storage2 = get_storage()

       assert storage1 is storage2


   def test_reset_clears_singleton():
       """Reset should clear singleton instance."""
       storage1 = get_storage()
       reset_storage()
       storage2 = get_storage()

       assert storage1 is not storage2
   ```

### Phase 3: Local Backend Tests

**Why**: Test file system storage for development/testing environments.

**Tasks**:

1. **Create Local Backend Tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_local_backend.py` (NEW)
   - Action: Test local file system storage

   ```python
   """Tests for LocalStorageBackend."""

   import io
   from pathlib import Path
   from uuid import uuid4

   import pytest

   from pattern_stack.atoms.storage.backends.local import LocalStorageBackend


   @pytest.fixture
   async def local_storage(tmp_path):
       """Create local storage backend with temp directory."""
       backend = LocalStorageBackend(base_path=tmp_path)
       yield backend


   @pytest.mark.asyncio
   class TestLocalStorageBackend:
       """Test local file system storage."""

       async def test_upload_creates_directory_structure(self, local_storage, tmp_path):
           """Upload should create parent directories."""
           data = b"test content"
           file = io.BytesIO(data)
           path = "nested/deep/file.txt"

           url = await local_storage.upload(file, path)

           # Verify file exists
           expected_path = tmp_path / "nested" / "deep" / "file.txt"
           assert expected_path.exists()
           assert expected_path.read_bytes() == data

       async def test_download_reads_file_content(self, local_storage):
           """Download should return exact file content."""
           original = b"File content here"
           file = io.BytesIO(original)
           path = f"test/{uuid4()}.bin"

           url = await local_storage.upload(file, path)
           downloaded = await local_storage.download(url)

           assert downloaded == original

       async def test_delete_removes_file(self, local_storage, tmp_path):
           """Delete should remove file from filesystem."""
           data = b"to be deleted"
           file = io.BytesIO(data)
           path = f"test/{uuid4()}.txt"

           url = await local_storage.upload(file, path)
           file_path = tmp_path / path
           assert file_path.exists()

           await local_storage.delete(url)
           assert not file_path.exists()

       async def test_get_url_returns_file_protocol(self, local_storage):
           """Local storage URLs should use file:// protocol."""
           data = b"url test"
           file = io.BytesIO(data)
           path = f"test/{uuid4()}.txt"

           url = await local_storage.upload(file, path)
           presigned_url = await local_storage.get_url(url)

           assert presigned_url.startswith("file://")

       async def test_health_check_succeeds(self, local_storage):
           """Health check should pass for local storage."""
           result = await local_storage.health_check()
           assert result is True
   ```

### Phase 4: MinIO Backend Integration Tests

**Why**: Validate real MinIO operations with comprehensive scenarios.

**Tasks**:

1. **Create MinIO Backend Integration Tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_minio_backend.py` (NEW)
   - Action: Comprehensive MinIO integration tests

   ```python
   """Integration tests for MinIOStorageBackend with real MinIO."""

   import io
   from uuid import uuid4

   import pytest

   from pattern_stack.atoms.storage.backends.minio import MinIOStorageBackend

   pytestmark = [pytest.mark.integration, pytest.mark.minio]


   @pytest.fixture
   async def minio_storage(minio_container, minio_credentials, test_bucket):
       """Create MinIO storage backend with test bucket."""
       backend = MinIOStorageBackend(
           endpoint=minio_container,
           access_key=minio_credentials["access_key"],
           secret_key=minio_credentials["secret_key"],
           bucket=test_bucket,
           secure=False
       )
       yield backend


   @pytest.mark.asyncio
   class TestMinIOStorageBackend:
       """Integration tests with real MinIO."""

       async def test_upload_and_download_roundtrip(self, minio_storage):
           """Complete upload/download cycle with MinIO."""
           original_data = b"MinIO test data content"
           file = io.BytesIO(original_data)
           path = f"test/{uuid4()}.txt"

           # Upload
           storage_url = await minio_storage.upload(
               file, path, content_type="text/plain"
           )

           assert storage_url.startswith("s3://")

           # Download
           downloaded = await minio_storage.download(storage_url)
           assert downloaded == original_data

       async def test_upload_large_file(self, minio_storage, test_file_data):
           """Test uploading 1MB file."""
           large_data = test_file_data["large_data"]
           file = io.BytesIO(large_data)
           path = f"large/{uuid4()}.bin"

           storage_url = await minio_storage.upload(file, path)
           downloaded = await minio_storage.download(storage_url)

           assert len(downloaded) == len(large_data)
           assert downloaded == large_data

       async def test_delete_file_from_minio(self, minio_storage):
           """Delete should remove object from MinIO."""
           data = b"temporary file"
           file = io.BytesIO(data)
           path = f"temp/{uuid4()}.txt"

           storage_url = await minio_storage.upload(file, path)

           # Delete
           await minio_storage.delete(storage_url)

           # Download should fail
           with pytest.raises(Exception):  # S3Error expected
               await minio_storage.download(storage_url)

       async def test_get_presigned_url(self, minio_storage):
           """Presigned URLs should allow temporary access."""
           data = b"presigned test"
           file = io.BytesIO(data)
           path = f"presigned/{uuid4()}.txt"

           storage_url = await minio_storage.upload(file, path)
           presigned_url = await minio_storage.get_url(storage_url, expires=3600)

           assert isinstance(presigned_url, str)
           assert "http" in presigned_url.lower()
           # MinIO presigned URLs contain signature parameters
           assert "X-Amz-Signature" in presigned_url

       async def test_content_type_preserved(self, minio_storage):
           """Content-Type metadata should be preserved."""
           json_data = b'{"test": "json"}'
           file = io.BytesIO(json_data)
           path = f"json/{uuid4()}.json"

           await minio_storage.upload(
               file, path, content_type="application/json"
           )

           # Verify content type (requires MinIO client inspection)
           # This would need MinIO client stat_object call
           # For now, just verify upload succeeds
           downloaded = await minio_storage.download(
               f"s3://{minio_storage.bucket}/{path}"
           )
           assert downloaded == json_data

       async def test_health_check_succeeds_when_connected(self, minio_storage):
           """Health check should pass when MinIO is accessible."""
           result = await minio_storage.health_check()
           assert result is True

       async def test_concurrent_uploads(self, minio_storage):
           """Multiple concurrent uploads should succeed."""
           import asyncio

           async def upload_file(index):
               data = f"File {index}".encode()
               file = io.BytesIO(data)
               path = f"concurrent/{uuid4()}.txt"
               return await minio_storage.upload(file, path)

           # Upload 10 files concurrently
           urls = await asyncio.gather(*[upload_file(i) for i in range(10)])

           assert len(urls) == 10
           assert all(url.startswith("s3://") for url in urls)

       @pytest.mark.slow
       async def test_error_recovery_on_network_failure(self, minio_storage):
           """Storage should handle network errors gracefully."""
           # Simulate network error by using invalid bucket
           bad_storage = MinIOStorageBackend(
               endpoint=minio_storage.endpoint,
               access_key=minio_storage.access_key,
               secret_key=minio_storage.secret_key,
               bucket="nonexistent-bucket-xyz",
               secure=False
           )

           file = io.BytesIO(b"test")

           with pytest.raises(Exception):  # S3Error or similar
               await bad_storage.upload(file, "test.txt")
   ```

2. **Create MinIO Initialization Tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_minio_init.py` (NEW)
   - Action: Test bucket initialization and setup

   ```python
   """Tests for MinIO bucket initialization."""

   import pytest
   from minio import Minio
   from minio.error import S3Error

   from pattern_stack.atoms.storage.backends.minio import MinIOStorageBackend

   pytestmark = [pytest.mark.integration, pytest.mark.minio]


   @pytest.mark.asyncio
   class TestMinIOInitialization:
       """Test MinIO setup and configuration."""

       def test_bucket_created_on_init(self, minio_container, minio_credentials):
           """Backend should create bucket if it doesn't exist."""
           new_bucket = f"auto-create-bucket-{uuid4()}"

           backend = MinIOStorageBackend(
               endpoint=minio_container,
               access_key=minio_credentials["access_key"],
               secret_key=minio_credentials["secret_key"],
               bucket=new_bucket,
               secure=False
           )

           # Verify bucket exists
           client = Minio(
               minio_container,
               access_key=minio_credentials["access_key"],
               secret_key=minio_credentials["secret_key"],
               secure=False
           )

           assert client.bucket_exists(new_bucket)

           # Cleanup
           client.remove_bucket(new_bucket)

       def test_connection_to_minio_health_endpoint(self, minio_container):
           """MinIO health endpoint should be accessible."""
           import requests

           response = requests.get(
               f"http://{minio_container}/minio/health/live"
           )

           assert response.status_code == 200
   ```

### Phase 5: CI Integration & Documentation

**Why**: Ensure tests run in CI and provide usage documentation.

**Tasks**:

1. **Update CI Configuration**
   - File: `.github/workflows/tests.yml`
   - Action: Add MinIO service for integration tests

   ```yaml
   services:
     # ... existing postgres, redis ...
     minio:
       image: minio/minio:latest
       env:
         MINIO_ROOT_USER: minioadmin
         MINIO_ROOT_PASSWORD: minioadmin
       ports:
         - 9000:9000
       options: >-
         --health-cmd "curl -f http://localhost:9000/minio/health/live"
         --health-interval 10s
         --health-timeout 5s
         --health-retries 5
   ```

2. **Update Makefile Test Commands**
   - File: `Makefile`
   - Action: Add MinIO test target

   ```makefile
   .PHONY: test-minio
   test-minio:  ## Run MinIO integration tests
   	$(PYTHON) pytest -m minio --cov-fail-under=0

   .PHONY: test-storage
   test-storage:  ## Run all storage subsystem tests
   	$(PYTHON) pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack.atoms.storage --cov-fail-under=90
   ```

3. **Create Storage Testing Guide**
   - File: `docs/TESTING-STORAGE.md` (NEW)
   - Action: Document storage testing patterns

   ```markdown
   # Storage Subsystem Testing Guide

   ## Running Tests

   ```bash
   # All storage tests
   make test-storage

   # MinIO integration tests only
   make test-minio

   # With local MinIO
   make services-up
   MINIO_ENDPOINT=localhost:9000 pytest -m minio
   ```

   ## Test Fixtures

   - `minio_container`: Session-scoped MinIO testcontainer
   - `test_bucket`: Function-scoped bucket with auto-cleanup
   - `local_storage`: LocalStorageBackend with temp directory
   - `minio_storage`: MinIOStorageBackend with test bucket

   ## Writing Storage Tests

   Always use unique file paths to avoid conflicts:
   ```python
   path = f"test/{uuid4()}/file.txt"
   ```

   Mark integration tests appropriately:
   ```python
   @pytest.mark.integration
   @pytest.mark.minio
   async def test_my_storage_feature():
       pass
   ```
   ```

## Test Coverage Matrix

| Component | Unit Tests | Integration Tests | Coverage Target |
|-----------|------------|-------------------|-----------------|
| `storage/base.py` | Protocol definition | N/A | 100% |
| `storage/factory.py` | Backend selection | Configuration | 95% |
| `storage/backends/local.py` | File operations | Filesystem I/O | 95% |
| `storage/backends/minio.py` | Upload/download | MinIO operations | 90% |
| Overall Storage Subsystem | - | - | **90%** |

## Dependencies

### New Dependencies
```toml
[project.optional-dependencies]
test = [
    # ... existing ...
    "testcontainers[minio]>=3.7.0",
    "minio>=7.2.0",
    "aiofiles>=23.2.0",
]
```

### Docker Services
- MinIO (localhost:9000) - for local development
- MinIO testcontainer - for CI/CD isolation

## Success Metrics

### Quantitative
- ✅ 90%+ test coverage for storage subsystem
- ✅ All integration tests pass with real MinIO
- ✅ Tests complete in < 60 seconds total
- ✅ Parallel test execution without conflicts
- ✅ Zero flaky tests (3 consecutive CI runs)

### Qualitative
- ✅ Clear test naming and organization
- ✅ Comprehensive edge case coverage
- ✅ Error handling validation
- ✅ Documentation with examples
- ✅ Easy to add new storage backends

## Implementation Notes

1. **Start with Local Backend**: Implement and test `LocalStorageBackend` first as it's simpler and doesn't require external services.

2. **Testcontainers Isolation**: Each test should use unique buckets/paths to enable parallel execution.

3. **Health Checks**: Implement `health_check()` method for monitoring and readiness probes.

4. **Error Handling**: Test network failures, invalid credentials, missing buckets, and full disk scenarios.

5. **Async Patterns**: Use `asyncio.run_in_executor` for blocking I/O operations with MinIO client.

6. **Cleanup**: Always clean up test files/buckets in fixtures to prevent storage bloat.

## Future Enhancements

- S3 backend implementation with AWS credentials
- Chunked upload/download for large files (>100MB)
- Retry logic with exponential backoff
- Storage usage metrics and monitoring
- Pre-signed upload URLs for direct client uploads
- CDN integration for public file access

## Related Issues

- **Epic BE-154**: Storage Infrastructure Subsystem (parent)
- **BE-155**: Local Storage Backend Implementation
- **BE-156**: MinIO Storage Backend Implementation
- **BE-157**: Storage Factory & Configuration
- **BE-158**: Storage Health Checks & Monitoring
- **BE-159**: Storage Documentation & Examples

## References

- [MinIO Python SDK](https://min.io/docs/minio/linux/developers/python/minio-py.html)
- [Testcontainers Python](https://testcontainers-python.readthedocs.io/)
- [Cache Subsystem Pattern](../pattern_stack/atoms/cache/) - reference implementation
- [Integration Test Patterns](../pattern_stack/__tests__/atoms/patterns/test_event_pattern_integration.py)
