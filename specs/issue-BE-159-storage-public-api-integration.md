# Feature: Storage Subsystem Public API & Integration

## Metadata
- **Issue**: `BE-159`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T20:17:52Z
- **Session**: `2025-11-15_generate-spec_be-159_manual`
- **Parent Epic**: BE-154 (Storage Infrastructure Subsystem)

## Issue Context

### Problem Statement
The Storage Infrastructure Subsystem (epic BE-154) requires a clean, user-friendly public API that mirrors the successful pattern established by the cache subsystem. Currently, the storage subsystem has backend implementations (LocalStorageBackend, MinIOStorageBackend) but lacks:
- A unified public API in `__init__.py` with convenience functions
- Simple function-based interface for common storage operations (upload, download, delete)
- Proper exports and module structure for easy integration
- Documentation showing developers how to use storage without needing to understand backend details

Without this public API layer, developers must:
- Directly instantiate backend classes
- Understand factory patterns and backend selection
- Write more boilerplate code for simple operations
- Manage backend instances manually

### Solution Approach
Create a comprehensive public API in `pattern_stack/atoms/storage/__init__.py` that provides:

1. **Convenience Functions**: Async helper functions for common operations
   - `storage_upload()` - Upload file to configured backend
   - `storage_download()` - Download file from storage
   - `storage_delete()` - Delete file from storage
   - `storage_get_url()` - Get presigned/access URL
   - `storage_clear()` - Clear storage (primarily for testing)

2. **Clean Exports**: Export essential classes and functions
   - `StorageBackend` Protocol (type hints)
   - `get_storage()` singleton accessor
   - `reset_storage()` test helper
   - All convenience functions

3. **Integration Pattern**: Follow cache subsystem's proven approach
   - Settings-driven backend selection
   - Singleton pattern for performance
   - Default namespace handling
   - Automatic namespace resolution from settings

### Success Criteria
- ✅ Public API module (`__init__.py`) with 5 convenience functions
- ✅ Clean exports with proper `__all__` declaration
- ✅ Docstrings explaining each function's purpose and usage
- ✅ Follows cache subsystem pattern exactly
- ✅ Integration with settings for default paths/buckets
- ✅ All functions are async
- ✅ Type hints throughout
- ✅ Comprehensive tests (80%+ coverage)
- ✅ Usage examples in docstrings
- ✅ No breaking changes to existing backend implementations

## Codebase Analysis

### Relevant Patterns

**1. Cache Subsystem Public API** (Reference Implementation)

File: `pattern_stack/atoms/cache/__init__.py` (80 lines)

Pattern observed:
```python
"""Cache subsystem - provides caching with swappable backends.

Public API:
- CacheBase: abstract contract for cache backends
- get_cache(): obtain the configured cache instance (singleton)
- reset_cache(): reset the singleton (primarily for tests)
- cache_get/cache_set/cache_delete/cache_clear: convenience async helpers
"""

from pattern_stack.atoms.cache.base import CacheBase
from pattern_stack.atoms.cache.factory import get_cache, reset_cache

async def cache_get(key: str, namespace: str | None = None) -> Any | None:
    """Convenience function to get a value from the cache."""
    cache = get_cache()
    ns = namespace or _get_namespace_default()
    return await cache.get(key, namespace=ns)

# Similar pattern for cache_set, cache_delete, cache_clear

__all__ = [
    "CacheBase",
    "cache_clear",
    "cache_delete",
    "cache_get",
    "cache_set",
    "get_cache",
    "reset_cache",
]
```

**Key Insights**:
- Module docstring explains the public API clearly
- Convenience functions delegate to singleton backend
- Default namespace resolution via private helper function
- All convenience functions are async
- Clean `__all__` exports for IDE autocomplete
- Functions named with subsystem prefix (`cache_*`, so storage should use `storage_*`)

**2. Events Subsystem Public API** (Alternative Reference)

File: `pattern_stack/atoms/shared/events/__init__.py` (88 lines)

Pattern observed:
- Comprehensive exports of all public classes and functions
- Clear categorization via comments (Core, Backends, Bus, Models, Service, etc.)
- Exports factory functions: `get_event_store()`, `reset_event_store()`
- Exports backend implementations for explicit use
- Large `__all__` list for comprehensive public API

**Key Insights**:
- Larger subsystems export more symbols
- Storage is similar to cache (simpler than events)
- Should export both convenience functions AND underlying classes
- Users can choose simple API (convenience functions) or advanced (direct backend)

**3. Storage Backend Protocol** (From Architecture Doc)

```python
# atoms/storage/base.py (expected structure)
class StorageBackend(Protocol):
    async def upload(
        self,
        file: BinaryIO,
        path: str,
        content_type: str | None = None
    ) -> str:
        """Upload file and return URL"""
        ...

    async def download(self, path: str) -> bytes:
        """Download file"""
        ...

    async def delete(self, path: str) -> None:
        """Delete file"""
        ...

    async def get_url(self, path: str, expires: int = 3600) -> str:
        """Get presigned URL"""
        ...
```

**Key Insights**:
- 4 core methods: upload, download, delete, get_url
- Convenience functions should mirror these methods
- All return values should be preserved (upload → URL, download → bytes)
- Optional parameters (content_type, expires) should have sensible defaults

**4. Factory Pattern** (Expected)

```python
# atoms/storage/factory.py (expected structure)
_storage_instance: StorageBackend | None = None

def get_storage() -> StorageBackend:
    """Get the configured storage instance (singleton)."""
    global _storage_instance

    if _storage_instance is None:
        settings = get_settings()
        backend = settings.STORAGE_BACKEND  # "local" or "minio"

        if backend == "local":
            from pattern_stack.atoms.storage.backends.local import LocalStorageBackend
            _storage_instance = LocalStorageBackend(base_path=settings.STORAGE_LOCAL_PATH)
        elif backend == "minio":
            from pattern_stack.atoms.storage.backends.minio import MinIOStorageBackend
            _storage_instance = MinIOStorageBackend(...)

    return _storage_instance

def reset_storage() -> None:
    """Reset storage instance (primarily for testing)."""
    global _storage_instance
    _storage_instance = None
```

### Similar Implementations

**Reference 1**: `pattern_stack/atoms/cache/__init__.py`
- Lines: 80
- Convenience functions: 4 (`cache_get`, `cache_set`, `cache_delete`, `cache_clear`)
- Exports: 7 items
- Pattern: Namespace resolution via private helper
- Usage: `await cache_get("key")` - simple, clean

**Reference 2**: `pattern_stack/atoms/cache/factory.py`
- Singleton pattern with global variable
- Settings-driven backend selection
- Lazy initialization (only creates backend when first accessed)
- `reset_cache()` for test isolation

### Architectural Constraints

**1. Atomic Architecture v2.1 Compliance**
- This is atoms layer code (infrastructure subsystem)
- Can only import from other atoms (shared, config, etc.)
- Cannot import from features, molecules, or organisms
- Must be domain-agnostic (no business logic)

**2. Subsystem Pattern Requirements**
- Follow cache subsystem pattern exactly
- Base Protocol → Backends → Factory → Public API
- Singleton backend instance for performance
- Settings-driven configuration
- Test isolation via reset function

**3. Import Rules**
- Public API imports from: base, factory, backends (for export)
- Convenience functions delegate to factory's singleton
- No circular imports
- All imports use absolute paths

**4. Type Safety**
- Full type hints (enforced by MyPy)
- Protocol for backend interface
- TYPE_CHECKING imports for circular dependency prevention
- Return types must match backend method signatures

**5. Async-First Design**
- All public functions must be async
- Use `await` for backend method calls
- No blocking I/O operations

## Implementation Plan

### Phase 1: Foundation - Module Structure Setup

**Why**: Establish the public API module structure before implementing convenience functions.

**Tasks**:

1. **Create __init__.py skeleton**
   - File: `pattern_stack/atoms/storage/__init__.py` (NEW)
   - Action: Create module with docstring and imports
   - Pattern: Follow cache subsystem's module docstring format

2. **Import core components**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Import StorageBackend, get_storage, reset_storage
   - Pattern: Use TYPE_CHECKING for Protocol imports if needed

### Phase 2: Core Implementation - Convenience Functions

**Why**: Provide simple, user-friendly functions for common storage operations.

**Tasks**:

1. **Implement storage_upload()**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async function delegating to backend.upload()
   - Pattern: Accept file, path, optional content_type; delegate to singleton

2. **Implement storage_download()**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async function delegating to backend.download()
   - Pattern: Accept path; return bytes

3. **Implement storage_delete()**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async function delegating to backend.delete()
   - Pattern: Accept path; return bool (success)

4. **Implement storage_get_url()**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async function delegating to backend.get_url()
   - Pattern: Accept path and optional expires; return URL string

5. **Implement storage_clear()** (test helper)
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async function for clearing storage
   - Pattern: Primarily for testing; may not be implemented by all backends

### Phase 3: Integration - Settings & Defaults

**Why**: Integrate with Pattern Stack settings for default paths and buckets.

**Tasks**:

1. **Create default path resolver**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Add private helper `_get_default_bucket()` or similar
   - Pattern: Read from settings like cache does with `_get_namespace_default()`

2. **Add settings integration**
   - File: `pattern_stack/atoms/config/settings.py` (UPDATE)
   - Action: Verify storage settings exist (STORAGE_BACKEND, STORAGE_DEFAULT_BUCKET, etc.)
   - Pattern: Add defaults if missing

### Phase 4: Documentation & Exports

**Why**: Ensure discoverability and usability of the public API.

**Tasks**:

1. **Write comprehensive docstrings**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Add docstrings to all functions with usage examples
   - Pattern: Google-style docstrings with Args, Returns, Examples

2. **Define __all__ exports**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create `__all__` list with all public symbols
   - Pattern: Alphabetically sorted, includes functions and classes

3. **Add module-level docstring**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Write clear module docstring explaining public API
   - Pattern: Mirror cache subsystem's docstring format

### Phase 5: Testing

**Why**: Validate public API works correctly with both backends.

**Tasks**:

1. **Create public API tests**
   - File: `pattern_stack/__tests__/atoms/storage/test_public_api.py` (NEW)
   - Action: Test convenience functions with mock backends
   - Pattern: Parametrized tests for local and minio backends

2. **Test default path resolution**
   - File: `pattern_stack/__tests__/atoms/storage/test_public_api.py`
   - Action: Test settings integration
   - Pattern: Mock settings and verify correct defaults

3. **Test singleton behavior**
   - File: `pattern_stack/__tests__/atoms/storage/test_public_api.py`
   - Action: Verify reset_storage() clears singleton
   - Pattern: Similar to cache tests

## Detailed Task Breakdown

### Task 1: Create Module Skeleton

**File**: `pattern_stack/atoms/storage/__init__.py` (NEW)

**Action**: Create the public API module with structure and imports

**Implementation Guidance**:
```python
"""Storage subsystem - provides file storage with swappable backends.

Public API:
- StorageBackend: abstract contract for storage backends
- get_storage(): obtain the configured storage instance (singleton)
- reset_storage(): reset the singleton (primarily for tests)
- storage_upload/storage_download/storage_delete/storage_get_url: convenience async helpers
"""

from __future__ import annotations

from typing import Any, BinaryIO

from pattern_stack.atoms.storage.base import StorageBackend
from pattern_stack.atoms.storage.factory import get_storage, reset_storage


# Convenience functions will be added here


__all__ = [
    "StorageBackend",
    "get_storage",
    "reset_storage",
    "storage_upload",
    "storage_download",
    "storage_delete",
    "storage_get_url",
    "storage_clear",
]
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:1-16

**Tests**: Will be validated by import tests

---

### Task 2: Implement storage_upload()

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add async convenience function for file uploads

**Implementation Guidance**:
```python
async def storage_upload(
    file: BinaryIO,
    path: str,
    content_type: str | None = None,
    bucket: str | None = None,
) -> str:
    """Convenience function to upload a file to storage.

    Args:
        file: File-like object to upload (must support .read())
        path: Destination path within storage (e.g., "uploads/2024/file.pdf")
        content_type: MIME type (e.g., "application/pdf"). Optional.
        bucket: Storage bucket/container. If None, uses default from settings.

    Returns:
        Storage URL for the uploaded file (format depends on backend):
        - Local: "file:///path/to/file"
        - MinIO: "s3://bucket/path"

    Example:
        >>> with open("document.pdf", "rb") as f:
        ...     url = await storage_upload(f, "docs/document.pdf", "application/pdf")
        ...     print(url)  # "s3://mybucket/docs/document.pdf"
    """
    storage = get_storage()
    bucket_path = bucket or _get_default_bucket()
    # Prepend bucket to path if backend requires it
    full_path = f"{bucket_path}/{path}" if bucket_path else path
    return await storage.upload(file, full_path, content_type=content_type)
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:30-46 (`cache_set`)

**Tests**: Test with both local and minio backends

---

### Task 3: Implement storage_download()

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add async convenience function for file downloads

**Implementation Guidance**:
```python
async def storage_download(path: str, bucket: str | None = None) -> bytes:
    """Convenience function to download a file from storage.

    Args:
        path: Path to file in storage (e.g., "uploads/2024/file.pdf")
        bucket: Storage bucket/container. If None, uses default from settings.

    Returns:
        File contents as bytes

    Raises:
        FileNotFoundError: If file doesn't exist in storage
        PermissionError: If access is denied

    Example:
        >>> data = await storage_download("docs/document.pdf")
        >>> with open("local_copy.pdf", "wb") as f:
        ...     f.write(data)
    """
    storage = get_storage()
    bucket_path = bucket or _get_default_bucket()
    full_path = f"{bucket_path}/{path}" if bucket_path else path
    return await storage.download(full_path)
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:18-27 (`cache_get`)

**Tests**: Test download of uploaded file, test error handling

---

### Task 4: Implement storage_delete()

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add async convenience function for file deletion

**Implementation Guidance**:
```python
async def storage_delete(path: str, bucket: str | None = None) -> bool:
    """Convenience function to delete a file from storage.

    Args:
        path: Path to file in storage (e.g., "uploads/2024/file.pdf")
        bucket: Storage bucket/container. If None, uses default from settings.

    Returns:
        True if file was deleted, False if file didn't exist

    Example:
        >>> deleted = await storage_delete("docs/old_document.pdf")
        >>> if deleted:
        ...     print("File removed successfully")
    """
    storage = get_storage()
    bucket_path = bucket or _get_default_bucket()
    full_path = f"{bucket_path}/{path}" if bucket_path else path

    try:
        await storage.delete(full_path)
        return True
    except FileNotFoundError:
        return False
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:49-53 (`cache_delete`)

**Tests**: Test deletion of existing and non-existing files

---

### Task 5: Implement storage_get_url()

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add async convenience function for getting access URLs

**Implementation Guidance**:
```python
async def storage_get_url(
    path: str,
    expires: int = 3600,
    bucket: str | None = None,
) -> str:
    """Convenience function to get a presigned/access URL for a file.

    For backends supporting presigned URLs (like MinIO/S3), this returns a
    time-limited URL that allows direct access without authentication.

    For local storage, returns the file:// path.

    Args:
        path: Path to file in storage (e.g., "uploads/2024/file.pdf")
        expires: URL expiration time in seconds (default: 3600 = 1 hour)
        bucket: Storage bucket/container. If None, uses default from settings.

    Returns:
        Access URL (format depends on backend):
        - MinIO: "http://minio:9000/bucket/path?X-Amz-..."
        - Local: "file:///path/to/file"

    Example:
        >>> url = await storage_get_url("docs/report.pdf", expires=7200)
        >>> print(url)  # Share this URL with users for 2 hours
    """
    storage = get_storage()
    bucket_path = bucket or _get_default_bucket()
    full_path = f"{bucket_path}/{path}" if bucket_path else path
    return await storage.get_url(full_path, expires=expires)
```

**Reference**: Storage backend architecture document

**Tests**: Test URL generation with different expiry times

---

### Task 6: Implement storage_clear()

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add async convenience function for clearing storage (test helper)

**Implementation Guidance**:
```python
async def storage_clear(bucket: str | None = None) -> None:
    """Convenience function to clear all files from storage.

    WARNING: This deletes all files! Primarily intended for testing.

    Args:
        bucket: Storage bucket/container to clear. If None, clears default bucket.

    Example:
        >>> # In test teardown
        >>> await storage_clear()  # Clean up test files
    """
    storage = get_storage()
    bucket_path = bucket or _get_default_bucket()

    # Note: Not all backends may implement this efficiently
    # Local backend can delete directory contents
    # MinIO backend can list and delete all objects
    if hasattr(storage, "clear"):
        await storage.clear(bucket_path)
    else:
        # Fallback: Not implemented for this backend
        raise NotImplementedError(
            f"{type(storage).__name__} does not implement clear()"
        )
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:56-64 (`cache_clear`)

**Tests**: Test in test suite teardown

---

### Task 7: Add Default Bucket Helper

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Add private helper for default bucket resolution

**Implementation Guidance**:
```python
def _get_default_bucket() -> str:
    """Get default storage bucket from settings.

    Returns empty string if no default is configured (backend handles it).
    """
    from pattern_stack.atoms.config.settings import get_settings

    settings = get_settings()
    return getattr(settings, "STORAGE_DEFAULT_BUCKET", "")
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`:66-70 (`_get_namespace_default`)

**Tests**: Test with mocked settings

---

### Task 8: Update Settings (If Needed)

**File**: `pattern_stack/atoms/config/settings.py`

**Action**: Verify storage settings exist, add if missing

**Implementation Guidance**:
```python
class Settings(BaseSettings):
    # ... existing settings ...

    # Storage Backend Settings
    STORAGE_BACKEND: str = Field(
        default="local",
        description="Storage backend: local, minio, s3"
    )

    STORAGE_DEFAULT_BUCKET: str = Field(
        default="",
        description="Default storage bucket/container (empty = backend decides)"
    )

    STORAGE_LOCAL_PATH: Path = Field(
        default=Path("/tmp/pattern-stack-storage"),
        description="Local storage base path (for local backend)"
    )

    # MinIO-specific (if not already present)
    MINIO_ENDPOINT: str = Field(default="localhost:9000", description="MinIO endpoint")
    MINIO_ACCESS_KEY: str = Field(default="minioadmin", description="MinIO access key")
    MINIO_SECRET_KEY: str = Field(default="minioadmin", description="MinIO secret key")
    MINIO_BUCKET: str = Field(default="uploads", description="MinIO bucket name")
    MINIO_SECURE: bool = Field(default=False, description="Use HTTPS for MinIO")
```

**Reference**: Architecture document `ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md`:1036-1114

**Tests**: Verify settings load correctly

---

### Task 9: Write Comprehensive Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_public_api.py` (NEW)

**Action**: Create comprehensive test suite for public API

**Implementation Guidance**:
```python
"""Tests for storage subsystem public API (convenience functions)."""

import pytest
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, patch

from pattern_stack.atoms.storage import (
    StorageBackend,
    get_storage,
    reset_storage,
    storage_upload,
    storage_download,
    storage_delete,
    storage_get_url,
    storage_clear,
)


@pytest.fixture
def mock_storage():
    """Create mock storage backend."""
    storage = AsyncMock(spec=StorageBackend)
    storage.upload.return_value = "s3://bucket/path/file.txt"
    storage.download.return_value = b"file contents"
    storage.delete.return_value = None
    storage.get_url.return_value = "http://presigned-url"
    return storage


@pytest.mark.unit
class TestConvenienceFunctions:
    """Test convenience functions delegate correctly."""

    @pytest.mark.asyncio
    async def test_storage_upload(self, mock_storage):
        """storage_upload delegates to backend.upload()."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            file = BytesIO(b"test data")
            url = await storage_upload(file, "test/file.txt", "text/plain")

            assert url == "s3://bucket/path/file.txt"
            mock_storage.upload.assert_called_once()

    @pytest.mark.asyncio
    async def test_storage_download(self, mock_storage):
        """storage_download delegates to backend.download()."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            data = await storage_download("test/file.txt")

            assert data == b"file contents"
            mock_storage.download.assert_called_once()

    @pytest.mark.asyncio
    async def test_storage_delete(self, mock_storage):
        """storage_delete delegates to backend.delete()."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            result = await storage_delete("test/file.txt")

            assert result is True
            mock_storage.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_storage_get_url(self, mock_storage):
        """storage_get_url delegates to backend.get_url()."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            url = await storage_get_url("test/file.txt", expires=7200)

            assert url == "http://presigned-url"
            mock_storage.get_url.assert_called_once_with(
                "test/file.txt", expires=7200
            )


@pytest.mark.integration
class TestDefaultBucketResolution:
    """Test default bucket resolution from settings."""

    @pytest.mark.asyncio
    async def test_uses_default_bucket_when_not_specified(self, mock_storage):
        """Convenience functions use default bucket from settings."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            with patch("pattern_stack.atoms.storage._get_default_bucket", return_value="default-bucket"):
                file = BytesIO(b"test")
                await storage_upload(file, "file.txt")

                # Should prepend default bucket
                call_path = mock_storage.upload.call_args[0][1]
                assert "default-bucket" in call_path

    @pytest.mark.asyncio
    async def test_explicit_bucket_overrides_default(self, mock_storage):
        """Explicit bucket parameter overrides default."""
        with patch("pattern_stack.atoms.storage.get_storage", return_value=mock_storage):
            file = BytesIO(b"test")
            await storage_upload(file, "file.txt", bucket="custom-bucket")

            # Should use custom bucket
            call_path = mock_storage.upload.call_args[0][1]
            assert "custom-bucket" in call_path


@pytest.mark.unit
class TestSingletonBehavior:
    """Test singleton instance management."""

    def test_reset_storage_clears_singleton(self):
        """reset_storage() clears the singleton instance."""
        # Get storage (creates singleton)
        _ = get_storage()

        # Reset
        reset_storage()

        # Singleton should be cleared (next call creates new instance)
        # Note: This is implementation detail testing
        # Real test would verify behavior change after reset
```

**Reference**: Similar pattern from `pattern_stack/__tests__/atoms/cache/test_base_contract.py`

**Tests**: Self-testing file

---

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Public API module providing convenience functions and clean exports

**Structure**:
```python
# Module docstring (5 lines)
# Imports from base and factory (5 lines)
# Convenience functions:
#   - storage_upload (15 lines)
#   - storage_download (12 lines)
#   - storage_delete (15 lines)
#   - storage_get_url (20 lines)
#   - storage_clear (15 lines)
# Default bucket helper (8 lines)
# __all__ exports (10 lines)
# Total: ~105 lines
```

**Complexity**: Medium (follows established pattern)

**Pattern**: Based on `pattern_stack/atoms/cache/__init__.py`

---

#### `pattern_stack/__tests__/atoms/storage/test_public_api.py`
**Why**: Validate convenience functions and integration

**Structure**:
```python
# Imports and fixtures (20 lines)
# TestConvenienceFunctions class (50 lines)
#   - test_storage_upload
#   - test_storage_download
#   - test_storage_delete
#   - test_storage_get_url
#   - test_storage_clear
# TestDefaultBucketResolution class (30 lines)
#   - test_uses_default_bucket_when_not_specified
#   - test_explicit_bucket_overrides_default
# TestSingletonBehavior class (20 lines)
#   - test_reset_storage_clears_singleton
# Total: ~120 lines
```

**Complexity**: Medium

**Pattern**: Based on cache tests

---

### Files to Modify

#### `pattern_stack/atoms/config/settings.py`
**Why**: Ensure storage settings are present

**Changes**:
- Verify `STORAGE_BACKEND` field exists
- Verify `STORAGE_DEFAULT_BUCKET` field exists
- Verify `STORAGE_LOCAL_PATH` field exists
- Add if missing (unlikely, should be in BE-157/158)

**Lines affected**: 0-20 (only if settings missing)

**Complexity**: Low

---

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_public_api.py`

**Coverage Target**: 90%+ (all convenience functions and edge cases)

**Test Cases**:

1. **test_storage_upload_delegates_correctly**
   - Setup: Mock storage backend
   - Action: Call storage_upload()
   - Assert: Backend.upload() called with correct args

2. **test_storage_download_returns_bytes**
   - Setup: Mock backend returns test data
   - Action: Call storage_download()
   - Assert: Returns correct bytes

3. **test_storage_delete_handles_missing_file**
   - Setup: Mock backend raises FileNotFoundError
   - Action: Call storage_delete()
   - Assert: Returns False (not found)

4. **test_storage_get_url_with_custom_expiry**
   - Setup: Mock backend
   - Action: Call storage_get_url(expires=7200)
   - Assert: Backend called with correct expiry

5. **test_storage_clear_for_testing**
   - Setup: Mock backend
   - Action: Call storage_clear()
   - Assert: Backend.clear() called

6. **test_default_bucket_resolution**
   - Setup: Mock settings with default bucket
   - Action: Call storage_upload without bucket param
   - Assert: Default bucket prepended to path

7. **test_explicit_bucket_overrides_default**
   - Setup: Mock settings with default bucket
   - Action: Call storage_upload with explicit bucket
   - Assert: Explicit bucket used, not default

8. **test_empty_default_bucket_works**
   - Setup: Settings with STORAGE_DEFAULT_BUCKET = ""
   - Action: Call storage functions
   - Assert: No bucket prepended (backend handles it)

### Integration Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_storage_integration.py` (existing from BE-157/158)

**Test Cases**:
1. Upload and download with local backend
2. Upload and download with minio backend
3. Delete uploaded files
4. Get presigned URLs

### Edge Cases

1. **File-like object without .read()**
   - Scenario: Invalid file object passed to storage_upload
   - Expected: Raise TypeError or AttributeError
   - Test: Try with non-file object

2. **Download non-existent file**
   - Scenario: storage_download("missing.txt")
   - Expected: Raise FileNotFoundError
   - Test: Verify error propagates correctly

3. **Very large files**
   - Scenario: Upload 100MB+ file
   - Expected: Streaming upload works (no OOM)
   - Test: Integration test with large BytesIO

4. **Concurrent operations**
   - Scenario: Multiple uploads simultaneously
   - Expected: Singleton handles concurrency correctly
   - Test: asyncio.gather() with multiple uploads

## Dependencies

### Existing Dependencies Used

All dependencies already exist from BE-157 and BE-158:

- `pattern_stack.atoms.storage.base.StorageBackend` - Protocol
- `pattern_stack.atoms.storage.factory.get_storage` - Singleton accessor
- `pattern_stack.atoms.storage.factory.reset_storage` - Test helper
- `pattern_stack.atoms.config.settings.get_settings` - Settings access

### New Dependencies Needed

None - this issue only creates the public API wrapper.

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all tests
make test

# Run storage-specific tests
uv run pytest pattern_stack/__tests__/atoms/storage/test_public_api.py -v

# Run with coverage
uv run pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack/atoms/storage --cov-report=term-missing

# Type checking
make typecheck

# Linting
make lint

# Architecture validation
make validate

# All CI checks
make ci
```

All commands must pass with zero errors.

**Coverage Requirement**: 90%+ for public API module

## Implementation Notes

### Important Gotchas

1. **Bucket Handling Varies by Backend**
   - Local backend: bucket is part of path (no separate concept)
   - MinIO backend: bucket is a container (separate from path)
   - Solution: Let backend handle bucket semantics, just pass path

2. **File Object Position**
   - File-like objects have a position cursor
   - After reading, cursor is at end
   - Solution: Backend should handle this (seek(0) if needed)

3. **Async Context**
   - All functions MUST be async
   - Cannot use sync file operations
   - Solution: Use aiofiles or run_in_executor in backends

4. **Settings Access**
   - get_settings() must be called inside function (not at module level)
   - Settings may not be loaded at import time
   - Solution: Call get_settings() in _get_default_bucket()

5. **Test Isolation**
   - Tests must call reset_storage() in teardown
   - Otherwise singleton persists across tests
   - Solution: Add autouse fixture that resets

6. **Default Parameters**
   - Optional parameters (bucket, content_type, expires) need sensible defaults
   - None is used to trigger "use default" behavior
   - Empty string ("") means "no bucket prefix"

### Performance Considerations

**Singleton Pattern**:
- Backend created once and reused
- No per-request initialization overhead
- Thread-safe (async safe) for concurrent requests

**Async All The Way**:
- No blocking operations in public API
- Delegates to async backend methods
- Supports high concurrency

**Streaming Uploads**:
- Backends handle streaming internally
- Public API passes file object (not bytes)
- No memory exhaustion for large files

### Security Considerations

**Presigned URLs**:
- storage_get_url() returns time-limited URLs
- Default expiry: 3600 seconds (1 hour)
- Users should set shorter expiry for sensitive files

**Path Traversal Prevention**:
- Backends should validate paths (no "../" traversal)
- Public API trusts backend to sanitize
- Users should not build paths from untrusted input

**Access Control**:
- Public API has no permissions/auth
- Organism layer (API routes) must check permissions
- Example: Check user owns file before allowing download

### Future Enhancements

**Potential Improvements**:

1. **Batch Operations**
   - `storage_upload_many()` for bulk uploads
   - More efficient than loop

2. **Metadata Support**
   - Store custom metadata with files
   - `storage_upload(..., metadata={"author": "..."})`

3. **Progress Callbacks**
   - Track upload/download progress
   - `storage_upload(..., on_progress=callback)`

4. **Checksums/Validation**
   - Verify file integrity
   - `storage_upload(..., verify_checksum=True)`

5. **Streaming Downloads**
   - Async generator for large files
   - `async for chunk in storage_download_stream("large.mp4")`

**Not in Scope**:
- These are future enhancements
- Current implementation focuses on core operations
- Can be added in follow-up issues

## References

### Code References

- `pattern_stack/atoms/cache/__init__.py` - Reference implementation for public API pattern
- `pattern_stack/atoms/cache/factory.py` - Singleton pattern with settings
- `pattern_stack/atoms/shared/events/__init__.py` - Alternative public API example (more complex)
- `pattern_stack/atoms/config/settings.py` - Settings structure and field definitions

### Documentation

- `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md` - Storage subsystem architecture
- `docs/LINEAR-PROJECT-INFRASTRUCTURE-ROLLOUT.md` - Project context and epic structure
- `CLAUDE.md` - Project overview and architecture principles
- Epic BE-154 - Parent epic for Storage Infrastructure Subsystem
- Issue BE-157 - Storage Backend Protocol (base classes)
- Issue BE-158 - Storage Backend Implementations (Local, MinIO)

### Related Issues

**Dependencies**:
- BE-157: Storage Backend Protocol (must be complete)
- BE-158: Storage Backend Implementations (must be complete)
- BE-154: Storage Infrastructure Subsystem (parent epic)

**Sibling Issues**:
- BE-160: Storage Integration Tests (may reference public API)
- BE-161: Storage Documentation (will document public API)

## Estimated Effort

**Total Estimated Effort**: Small-Medium (4-6 hours)

**Breakdown**:
- Module creation and imports: 30 minutes
- Convenience functions (5 functions): 2 hours
- Default bucket helper: 30 minutes
- Documentation (docstrings): 1 hour
- Comprehensive tests: 1.5-2 hours
- Integration and validation: 30 minutes

**Complexity Factors**:
- Straightforward pattern (mirroring cache)
- Well-defined backend interface
- Clear reference implementation
- Minimal decision-making required

**Recommended Approach**:
1. **Hour 1**: Create skeleton, imports, module docstring
2. **Hour 2**: Implement 3 core functions (upload, download, delete)
3. **Hour 3**: Implement 2 additional functions (get_url, clear)
4. **Hour 4**: Write comprehensive docstrings and examples
5. **Hour 5-6**: Create tests and validate

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Next Step**:
```bash
/implement BE-159
```

The implementation will:
1. Create `pattern_stack/atoms/storage/__init__.py` with public API
2. Create `pattern_stack/__tests__/atoms/storage/test_public_api.py` with comprehensive tests
3. Verify settings integration (update if needed)
4. Run all validation commands
5. Ensure 90%+ test coverage
6. Pass all quality gates

**Implementation Notes**:
- Follow cache subsystem pattern exactly
- Write tests first (TDD) or concurrently
- Use mock backends for unit tests
- Verify integration with real backends
- Document all functions thoroughly
