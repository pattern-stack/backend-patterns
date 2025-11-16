# Task: Public API & Integration

## Metadata
- **Issue**: `BE-159`
- **Codebase**: `backend-patterns` (Pattern Stack framework)
- **Generated**: 2025-11-15
- **Session**: `2025-11-15_generate-spec_be-159_6953b1`
- **Type**: Feature (Infrastructure)
- **Epic**: BE-154: Storage Infrastructure Subsystem - Phase 1

## Issue Context

### Problem Statement
The storage subsystem (BE-154) is being implemented to provide S3-compatible object storage for Pattern Stack. While the core components (base class, backends, factory, schemas) are being built in sibling issues (BE-155 through BE-158), the subsystem lacks a clean, user-friendly public API. Users would need to:

- Import from multiple internal modules (`base`, `factory`, `schemas`, `exceptions`)
- Understand factory patterns and singleton management
- Write boilerplate for common operations
- Manually handle default parameter resolution

This creates friction and reduces developer experience. Pattern Stack's cache subsystem demonstrates the solution: a comprehensive public API in `__init__.py` that exports essential classes and provides async convenience functions for common operations.

### Solution Approach
Create a comprehensive public API layer for the storage subsystem that mirrors the established infrastructure subsystem pattern (documented in INFRASTRUCTURE-SUBSYSTEMS.md and implemented in atoms/cache/). This involves:

1. **Public API** (`atoms/storage/__init__.py`): Export base classes, factory functions, schemas, and exceptions. Provide async convenience functions that wrap factory calls for common operations (upload, download, delete, get URL, list files).

2. **Integration** (`atoms/__init__.py`): Integrate storage into the atoms layer's public namespace, ensuring it loads correctly and follows import conventions.

3. **Documentation**: Create comprehensive usage examples in `examples/storage_subsystem_demo.py` showing direct API usage, context manager patterns, error handling, and common workflows.

4. **Testing**: Write unit tests validating the public API (exports, convenience functions, type hints) and integration tests ensuring seamless loading within the atoms layer.

### Success Criteria
- Clean, intuitive storage API accessible via `from pattern_stack.atoms.storage import storage_upload, UploadResult`
- Convenience functions reduce common operations from 3-4 lines to a single async call
- All storage operations discoverable through autocomplete in IDEs
- Comprehensive examples demonstrate real-world usage patterns
- Type-safe with full MyPy validation (no type: ignore needed)
- 90%+ test coverage on public API layer
- Zero circular import issues or loading errors
- Matches cache subsystem's API quality and patterns

### User Impact
**Before** (without public API):
```python
from pattern_stack.atoms.storage.factory import get_storage
from pattern_stack.atoms.storage.schemas import UploadResult

async def upload_file(file_bytes: bytes) -> UploadResult:
    storage = get_storage()
    result = await storage.upload(
        file=file_bytes,
        category="attachments",
        filename="doc.pdf",
        metadata=None
    )
    return result
```

**After** (with public API):
```python
from pattern_stack.atoms.storage import storage_upload, UploadResult

async def upload_file(file_bytes: bytes) -> UploadResult:
    return await storage_upload(file_bytes, "attachments", "doc.pdf")
```

Benefits:
- 50% less boilerplate code
- Single import line vs multiple
- No need to understand factory pattern
- Clear, discoverable function names
- Consistent with Pattern Stack's cache subsystem

## Codebase Analysis

### Relevant Patterns

**Pattern 1: Infrastructure Subsystem Public API**
- **Reference**: `pattern_stack/atoms/cache/__init__.py`
- **Structure**:
  1. Module docstring listing public API items
  2. Imports from submodules (base, factory, schemas)
  3. Async convenience functions calling `get_{subsystem}()` internally
  4. Helper function for default settings resolution
  5. Explicit `__all__` export list
- **Application**: Storage subsystem follows identical pattern

**Pattern 2: Comprehensive Exports**
- **Reference**: `pattern_stack/atoms/api/__init__.py`
- **Structure**:
  1. Organized imports by submodule
  2. Alphabetized `__all__` list
  3. Clear module docstring categorizing exports
- **Application**: Storage exports organized by type (classes, functions, schemas, exceptions)

**Pattern 3: Convenience Function Pattern**
- **Reference**: `cache_get()`, `cache_set()` in `atoms/cache/__init__.py`
- **Characteristics**:
  1. Simple async wrapper around factory + method call
  2. Resolves defaults from settings when params are None
  3. Type-safe with full annotations
  4. Google-style docstrings with Args/Returns
- **Application**: `storage_upload()`, `storage_download()` follow same pattern

**Pattern 4: Type Safety with TYPE_CHECKING**
- **Reference**: `atoms/cache/factory.py`, `atoms/cache/base.py`
- **Pattern**:
  ```python
  from __future__ import annotations
  from typing import TYPE_CHECKING, Any

  if TYPE_CHECKING:
      from pattern_stack.atoms.storage.base import StorageBase
  ```
- **Purpose**: Avoid circular imports while maintaining type safety

### Similar Implementations

**Cache Subsystem** (`pattern_stack/atoms/cache/__init__.py`):
- 81 lines total
- 4 convenience functions (get, set, delete, clear)
- 7 exports in `__all__`
- Helper function `_get_namespace_default()` for settings
- Perfect reference for storage subsystem structure

**Key code to reference**:
- Lines 1-9: Module docstring structure
- Lines 18-27: Convenience function pattern (async, type hints, settings defaults)
- Lines 66-70: Settings default helper
- Lines 72-81: Complete `__all__` export list

### Architectural Constraints

1. **Atoms-Only Imports**: Storage can only import from `pattern_stack.atoms.*` (no features, molecules, organisms)

2. **No Cross-Feature Dependencies**: Storage is self-contained infrastructure subsystem

3. **Infrastructure Subsystem Pattern** (from INFRASTRUCTURE-SUBSYSTEMS.md):
   - Abstract base class (StorageBase) in `base.py`
   - Factory pattern (get_storage, reset_storage) in `factory.py`
   - Swappable backends in `backends/`
   - Public API in `__init__.py`
   - Configuration in `config.py`

4. **Type Safety**: Full type hints validated by MyPy (strict mode)

5. **Async-First**: All I/O operations must be async

6. **Clean Namespace**: Only items in `__all__` should be publicly accessible

7. **Google-Style Docstrings**: All public functions require comprehensive docstrings

## Implementation Plan

### Phase 1: Foundation - Public API Module

**Why**: Establish the core public API structure that exports essential storage components and provides convenience functions for common operations.

**Tasks**:

1. **Create `pattern_stack/atoms/storage/__init__.py`**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create module with comprehensive public API
   - Pattern: Mirror `atoms/cache/__init__.py` structure exactly
   - Content:
     - Module docstring (lines 1-9 of cache/__init__.py)
     - Import statements from submodules
     - 5 async convenience functions
     - Settings helper function
     - `__all__` export list

### Phase 2: Core Implementation - Convenience Functions

**Why**: Provide simple, one-line async functions for the most common storage operations, reducing boilerplate and improving developer experience.

**Tasks**:

1. **Implement `storage_upload()` convenience function**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async wrapper for upload operation
   - Pattern: Follow `cache_set()` pattern (lines 30-46 of cache/__init__.py)
   - Details:
     - Signature: `async def storage_upload(file: bytes | BinaryIO, category: str, filename: str, metadata: dict[str, Any] | None = None) -> UploadResult`
     - Calls `get_storage().upload(...)`
     - Google-style docstring with Args and Returns

2. **Implement `storage_download()` convenience function**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async wrapper for download operation
   - Signature: `async def storage_download(bucket: str, key: str) -> bytes`
   - Calls `get_storage().download(bucket, key)`

3. **Implement `storage_delete()` convenience function**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async wrapper for delete operation
   - Signature: `async def storage_delete(bucket: str, key: str) -> bool`
   - Calls `get_storage().delete(bucket, key)`

4. **Implement `storage_get_url()` convenience function**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async wrapper for presigned URL generation
   - Signature: `async def storage_get_url(bucket: str, key: str, expires_in: int = 3600) -> str`
   - Calls `get_storage().get_presigned_url(bucket, key, expires_in)`

5. **Implement `storage_list()` convenience function**
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Create async wrapper for listing files
   - Signature: `async def storage_list(bucket: str, prefix: str | None = None) -> list[FileMetadata]`
   - Calls `get_storage().list_files(bucket, prefix or "")`

### Phase 3: Integration - Atoms Layer

**Why**: Ensure storage subsystem is accessible through the atoms layer public namespace and loads without errors.

**Tasks**:

1. **Update `pattern_stack/atoms/__init__.py`**
   - File: `pattern_stack/atoms/__init__.py`
   - Action: Add storage import (currently file is empty except docstring)
   - Pattern: Review other atoms to determine if re-export is needed
   - Content:
     ```python
     """Atoms layer - shared utilities and infrastructure."""
     # Storage subsystem is available at pattern_stack.atoms.storage
     ```
   - Note: Atoms layer currently doesn't re-export subsystems (cache is accessed via `atoms.cache`, not `atoms`)

2. **Verify import paths**
   - File: N/A (verification task)
   - Action: Test import paths work correctly
   - Tests:
     - `from pattern_stack.atoms.storage import storage_upload` ✓
     - `from pattern_stack.atoms.storage import StorageBase, get_storage` ✓
     - `from pattern_stack.atoms import storage` ✓ (module import)

### Phase 4: Documentation - Usage Examples

**Why**: Provide comprehensive, runnable examples that demonstrate real-world usage patterns and help users understand the storage subsystem quickly.

**Tasks**:

1. **Create `examples/storage_subsystem_demo.py`**
   - File: `examples/storage_subsystem_demo.py`
   - Action: Create comprehensive demo showcasing all storage features
   - Pattern: Mirror `examples/cache_subsystem_demo.py` structure
   - Content:
     - Module docstring with run instructions
     - Upload file example (async function)
     - Download file example (async function)
     - Generate presigned URL example
     - List files by category example
     - Error handling examples (bucket not found, upload failure)
     - Context manager usage (if applicable)
     - Main function orchestrating all demos
     - `if __name__ == "__main__"` with asyncio.run()

### Phase 5: Testing - Validation

**Why**: Ensure public API works correctly, all exports are accessible, type hints are valid, and integration with atoms layer is seamless.

**Tasks**:

1. **Create `pattern_stack/__tests__/atoms/storage/test_public_api.py`**
   - File: `pattern_stack/__tests__/atoms/storage/test_public_api.py`
   - Action: Create unit tests for public API
   - Pattern: Reference cache tests
   - Test cases:
     - `test_all_exports_accessible`: Verify all items in `__all__` can be imported
     - `test_storage_upload_calls_factory`: Mock get_storage(), verify upload is called
     - `test_storage_download_calls_factory`: Verify download delegation
     - `test_storage_delete_calls_factory`: Verify delete delegation
     - `test_storage_get_url_calls_factory`: Verify presigned URL delegation
     - `test_storage_list_calls_factory`: Verify list delegation
     - `test_storage_upload_with_metadata`: Verify metadata is passed through
     - `test_convenience_functions_are_async`: Verify all convenience functions are coroutines

2. **Create `pattern_stack/__tests__/atoms/storage/test_atoms_integration.py`**
   - File: `pattern_stack/__tests__/atoms/storage/test_atoms_integration.py`
   - Action: Create integration tests
   - Test cases:
     - `test_import_from_atoms_storage`: Verify `from pattern_stack.atoms.storage import ...` works
     - `test_import_storage_module`: Verify `from pattern_stack.atoms import storage` works
     - `test_no_circular_imports`: Verify importing storage doesn't cause circular import errors
     - `test_storage_loads_without_errors`: Verify storage subsystem loads cleanly

## Detailed Task Breakdown

### Task 1: Create Storage Public API Module

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Create comprehensive public API module for storage subsystem

**Implementation Guidance**:

```python
"""Storage subsystem - provides object storage with swappable backends.

Public API:
- StorageBase: abstract contract for storage backends
- get_storage(): obtain the configured storage instance (singleton)
- reset_storage(): reset the singleton (primarily for tests)
- UploadResult, FileMetadata: Pydantic schemas for storage operations
- StorageError and subclasses: exception hierarchy
- storage_upload/storage_download/storage_delete/storage_get_url/storage_list: convenience async helpers
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, BinaryIO

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ConnectionError,
    DownloadError,
    ObjectNotFoundError,
    StorageError,
    UploadError,
)
from pattern_stack.atoms.storage.factory import get_storage, reset_storage
from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult

if TYPE_CHECKING:
    pass


async def storage_upload(
    file: bytes | BinaryIO,
    category: str,
    filename: str,
    metadata: dict[str, Any] | None = None,
) -> UploadResult:
    """Convenience function to upload a file to storage.

    Args:
        file: File content as bytes or file-like object
        category: Storage category (e.g., "attachments", "templates")
        filename: Name for the stored file
        metadata: Optional metadata dictionary

    Returns:
        UploadResult with bucket, key, URL, size, and content type

    Raises:
        StorageError: If upload fails
        BucketNotFoundError: If target bucket doesn't exist
    """
    storage = get_storage()
    return await storage.upload(
        file=file, category=category, filename=filename, metadata=metadata
    )


async def storage_download(bucket: str, key: str) -> bytes:
    """Convenience function to download a file from storage.

    Args:
        bucket: Bucket name
        key: Object key

    Returns:
        File content as bytes

    Raises:
        ObjectNotFoundError: If object doesn't exist
        DownloadError: If download fails
    """
    storage = get_storage()
    return await storage.download(bucket, key)


async def storage_delete(bucket: str, key: str) -> bool:
    """Convenience function to delete a file from storage.

    Args:
        bucket: Bucket name
        key: Object key

    Returns:
        True if object was deleted, False if it didn't exist

    Raises:
        StorageError: If deletion fails
    """
    storage = get_storage()
    return await storage.delete(bucket, key)


async def storage_get_url(
    bucket: str, key: str, expires_in: int = 3600
) -> str:
    """Convenience function to generate a presigned URL.

    Args:
        bucket: Bucket name
        key: Object key
        expires_in: URL expiration time in seconds (default: 1 hour)

    Returns:
        Presigned URL string

    Raises:
        ObjectNotFoundError: If object doesn't exist
        StorageError: If URL generation fails
    """
    storage = get_storage()
    return await storage.get_presigned_url(bucket, key, expires_in)


async def storage_list(
    bucket: str, prefix: str | None = None
) -> list[FileMetadata]:
    """Convenience function to list files in storage.

    Args:
        bucket: Bucket name
        prefix: Optional key prefix to filter results

    Returns:
        List of FileMetadata objects

    Raises:
        BucketNotFoundError: If bucket doesn't exist
        StorageError: If listing fails
    """
    storage = get_storage()
    return await storage.list_files(bucket, prefix or "")


__all__ = [
    # Base class
    "StorageBase",
    # Factory functions
    "get_storage",
    "reset_storage",
    # Schemas
    "FileMetadata",
    "UploadResult",
    # Exceptions
    "BucketNotFoundError",
    "ConnectionError",
    "DownloadError",
    "ObjectNotFoundError",
    "StorageError",
    "UploadError",
    # Convenience functions
    "storage_delete",
    "storage_download",
    "storage_get_url",
    "storage_list",
    "storage_upload",
]
```

**Reference**: `pattern_stack/atoms/cache/__init__.py` (entire file)

**Tests**: All tests in `test_public_api.py`

**Lines affected**: ~150 lines (new file)

**Complexity**: Low (follows established pattern exactly)

### Task 2: Create Storage Usage Examples

**File**: `examples/storage_subsystem_demo.py`

**Action**: Create comprehensive demo showing all storage subsystem features

**Implementation Guidance**:

```python
"""Storage subsystem demo: shows direct API and convenience function usage.

Run with:
  uv run python examples/storage_subsystem_demo.py

or with MinIO running:
  make services-up
  uv run python examples/storage_subsystem_demo.py

Features demonstrated:
1. Upload file to storage
2. Download file from storage
3. Generate presigned URL
4. List files by category
5. Delete file from storage
6. Error handling (bucket not found, object not found)
"""

from __future__ import annotations

import asyncio

from pattern_stack.atoms.storage import (
    UploadResult,
    storage_delete,
    storage_download,
    storage_get_url,
    storage_list,
    storage_upload,
)


async def demo_upload() -> None:
    """Demonstrate file upload."""
    print("\n=== Upload Demo ===")

    # Upload a simple file
    file_content = b"Hello, Pattern Stack storage!"
    result: UploadResult = await storage_upload(
        file=file_content,
        category="attachments",
        filename="demo.txt",
        metadata={"author": "demo", "type": "text"},
    )

    print(f"Uploaded file:")
    print(f"  Bucket: {result.bucket}")
    print(f"  Key: {result.key}")
    print(f"  Size: {result.size} bytes")
    print(f"  Content-Type: {result.content_type}")
    print(f"  URL: {result.url}")


async def demo_download() -> None:
    """Demonstrate file download."""
    print("\n=== Download Demo ===")

    # First upload a file
    file_content = b"Content to download"
    result = await storage_upload(
        file=file_content, category="attachments", filename="download-test.txt"
    )

    # Download it back
    downloaded = await storage_download(result.bucket, result.key)
    print(f"Downloaded {len(downloaded)} bytes")
    print(f"Content: {downloaded.decode()}")


async def demo_presigned_url() -> None:
    """Demonstrate presigned URL generation."""
    print("\n=== Presigned URL Demo ===")

    # Upload file
    result = await storage_upload(
        file=b"Shareable content", category="attachments", filename="share.txt"
    )

    # Generate URL valid for 1 hour
    url = await storage_get_url(result.bucket, result.key, expires_in=3600)
    print(f"Presigned URL (expires in 1 hour):")
    print(f"  {url}")


async def demo_list_files() -> None:
    """Demonstrate listing files."""
    print("\n=== List Files Demo ===")

    # Upload several files with same prefix
    for i in range(3):
        await storage_upload(
            file=f"File {i}".encode(),
            category="attachments",
            filename=f"demo/file_{i}.txt",
        )

    # List files with prefix
    files = await storage_list("uploads", prefix="demo/")
    print(f"Found {len(files)} files with prefix 'demo/':")
    for file in files:
        print(f"  - {file.key} ({file.size} bytes)")


async def demo_delete() -> None:
    """Demonstrate file deletion."""
    print("\n=== Delete Demo ===")

    # Upload file
    result = await storage_upload(
        file=b"Temporary content", category="attachments", filename="temp.txt"
    )
    print(f"Uploaded: {result.key}")

    # Delete it
    deleted = await storage_delete(result.bucket, result.key)
    print(f"Deleted: {deleted}")

    # Try to delete again (should return False)
    deleted_again = await storage_delete(result.bucket, result.key)
    print(f"Delete again: {deleted_again}")


async def demo_error_handling() -> None:
    """Demonstrate error handling."""
    print("\n=== Error Handling Demo ===")

    from pattern_stack.atoms.storage import ObjectNotFoundError

    # Try to download non-existent file
    try:
        await storage_download("uploads", "does-not-exist.txt")
    except ObjectNotFoundError as e:
        print(f"Caught expected error: {e}")


async def main() -> None:
    print("=== Pattern Stack Storage Subsystem Demo ===")
    print("Note: Requires MinIO or S3 to be configured")

    try:
        await demo_upload()
        await demo_download()
        await demo_presigned_url()
        await demo_list_files()
        await demo_delete()
        await demo_error_handling()

        print("\n✅ All demos completed successfully!")
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        print("Make sure MinIO is running: make services-up")


if __name__ == "__main__":
    asyncio.run(main())
```

**Reference**: `examples/cache_subsystem_demo.py` (entire file)

**Tests**: Manual execution validation

**Lines affected**: ~150 lines (new file)

**Complexity**: Low (demonstration code)

### Task 3: Create Public API Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_public_api.py`

**Action**: Create comprehensive unit tests for storage public API

**Implementation Guidance**:

```python
"""Unit tests for storage subsystem public API."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.storage import (
    BucketNotFoundError,
    FileMetadata,
    ObjectNotFoundError,
    StorageBase,
    StorageError,
    UploadResult,
    get_storage,
    reset_storage,
    storage_delete,
    storage_download,
    storage_get_url,
    storage_list,
    storage_upload,
)


@pytest.mark.asyncio
async def test_all_exports_accessible() -> None:
    """Verify all items in __all__ can be imported."""
    # Base class
    assert StorageBase is not None

    # Factory functions
    assert callable(get_storage)
    assert callable(reset_storage)

    # Schemas
    assert UploadResult is not None
    assert FileMetadata is not None

    # Exceptions
    assert issubclass(StorageError, Exception)
    assert issubclass(BucketNotFoundError, StorageError)
    assert issubclass(ObjectNotFoundError, StorageError)

    # Convenience functions
    assert callable(storage_upload)
    assert callable(storage_download)
    assert callable(storage_delete)
    assert callable(storage_get_url)
    assert callable(storage_list)


@pytest.mark.asyncio
async def test_storage_upload_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_upload calls get_storage().upload()."""
    # Create mock storage instance
    mock_storage = AsyncMock(spec=StorageBase)
    mock_result = UploadResult(
        bucket="uploads",
        key="test.txt",
        url="https://example.com/test.txt",
        size=100,
        content_type="text/plain",
        metadata={},
    )
    mock_storage.upload.return_value = mock_result

    # Mock get_storage() to return mock instance
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    # Call convenience function
    result = await storage_upload(
        file=b"test", category="attachments", filename="test.txt"
    )

    # Verify
    assert result == mock_result
    mock_storage.upload.assert_awaited_once_with(
        file=b"test", category="attachments", filename="test.txt", metadata=None
    )


@pytest.mark.asyncio
async def test_storage_download_calls_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify storage_download calls get_storage().download()."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.download.return_value = b"file content"

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    result = await storage_download("uploads", "test.txt")

    assert result == b"file content"
    mock_storage.download.assert_awaited_once_with("uploads", "test.txt")


@pytest.mark.asyncio
async def test_storage_delete_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_delete calls get_storage().delete()."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.delete.return_value = True

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    result = await storage_delete("uploads", "test.txt")

    assert result is True
    mock_storage.delete.assert_awaited_once_with("uploads", "test.txt")


@pytest.mark.asyncio
async def test_storage_get_url_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_get_url calls get_storage().get_presigned_url()."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.get_presigned_url.return_value = "https://example.com/presigned"

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    result = await storage_get_url("uploads", "test.txt", expires_in=3600)

    assert result == "https://example.com/presigned"
    mock_storage.get_presigned_url.assert_awaited_once_with(
        "uploads", "test.txt", 3600
    )


@pytest.mark.asyncio
async def test_storage_list_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_list calls get_storage().list_files()."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_files = [
        FileMetadata(
            bucket="uploads",
            key="file1.txt",
            size=100,
            content_type="text/plain",
            last_modified="2025-01-01T00:00:00Z",
            etag="abc123",
        )
    ]
    mock_storage.list_files.return_value = mock_files

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    result = await storage_list("uploads", prefix="test/")

    assert result == mock_files
    mock_storage.list_files.assert_awaited_once_with("uploads", "test/")


@pytest.mark.asyncio
async def test_storage_upload_with_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify metadata is passed through to storage.upload()."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_result = UploadResult(
        bucket="uploads",
        key="test.txt",
        url="https://example.com/test.txt",
        size=100,
        content_type="text/plain",
        metadata={"author": "test"},
    )
    mock_storage.upload.return_value = mock_result

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    metadata = {"author": "test", "version": "1.0"}
    await storage_upload(
        file=b"test", category="attachments", filename="test.txt", metadata=metadata
    )

    mock_storage.upload.assert_awaited_once()
    call_kwargs = mock_storage.upload.await_args.kwargs
    assert call_kwargs["metadata"] == metadata


@pytest.mark.asyncio
async def test_convenience_functions_are_async() -> None:
    """Verify all convenience functions are coroutines."""
    import inspect

    assert inspect.iscoroutinefunction(storage_upload)
    assert inspect.iscoroutinefunction(storage_download)
    assert inspect.iscoroutinefunction(storage_delete)
    assert inspect.iscoroutinefunction(storage_get_url)
    assert inspect.iscoroutinefunction(storage_list)


@pytest.mark.asyncio
async def test_storage_list_default_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_list uses empty string when prefix is None."""
    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.list_files.return_value = []

    monkeypatch.setattr(
        "pattern_stack.atoms.storage.get_storage", lambda: mock_storage
    )

    await storage_list("uploads", prefix=None)

    mock_storage.list_files.assert_awaited_once_with("uploads", "")
```

**Reference**: `pattern_stack/__tests__/atoms/cache/test_factory.py`

**Tests**: Pytest execution (`make test`)

**Lines affected**: ~170 lines (new file)

**Complexity**: Low (standard mock-based testing)

### Task 4: Create Integration Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_atoms_integration.py`

**Action**: Verify storage integrates cleanly with atoms layer

**Implementation Guidance**:

```python
"""Integration tests for storage subsystem with atoms layer."""

from __future__ import annotations

import pytest


def test_import_from_atoms_storage() -> None:
    """Verify imports from pattern_stack.atoms.storage work."""
    from pattern_stack.atoms.storage import (
        StorageBase,
        UploadResult,
        get_storage,
        storage_upload,
    )

    assert StorageBase is not None
    assert UploadResult is not None
    assert callable(get_storage)
    assert callable(storage_upload)


def test_import_storage_module() -> None:
    """Verify importing storage module works."""
    from pattern_stack.atoms import storage

    assert hasattr(storage, "get_storage")
    assert hasattr(storage, "storage_upload")
    assert hasattr(storage, "StorageBase")


def test_no_circular_imports() -> None:
    """Verify importing storage doesn't cause circular imports."""
    try:
        import pattern_stack.atoms.storage  # noqa: F401
    except ImportError as e:
        pytest.fail(f"Circular import detected: {e}")


@pytest.mark.asyncio
async def test_storage_loads_without_errors() -> None:
    """Verify storage subsystem loads cleanly."""
    from pattern_stack.atoms.storage import get_storage, reset_storage

    # Reset to force fresh initialization
    reset_storage()

    # Should load without errors (will use memory backend by default)
    storage = get_storage()
    assert storage is not None
```

**Reference**: Integration test patterns from cache tests

**Tests**: Pytest execution

**Lines affected**: ~45 lines (new file)

**Complexity**: Low (import validation)

### Task 5: Update Atoms Layer Integration

**File**: `pattern_stack/atoms/__init__.py`

**Action**: Verify storage is accessible through atoms layer (no code changes needed)

**Implementation Guidance**:

The atoms layer `__init__.py` is currently minimal (just a docstring). Storage subsystem will be accessible via:
- `from pattern_stack.atoms.storage import ...` (direct import)
- `from pattern_stack.atoms import storage` (module import)

This matches the cache subsystem pattern. No changes to `atoms/__init__.py` are required.

**Verification**: Test via `test_atoms_integration.py`

**Reference**: Current `pattern_stack/atoms/__init__.py` (lines 1-2)

**Complexity**: None (no changes needed)

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Provide clean public API for storage subsystem

**Structure**:
- Module docstring (9 lines)
- Imports from submodules (20 lines)
- 5 async convenience functions (60 lines)
- `__all__` export list (25 lines)

**Total lines**: ~150

**Pattern**: Based on `pattern_stack/atoms/cache/__init__.py`

**Complexity**: Low (follows established pattern)

---

#### `examples/storage_subsystem_demo.py`
**Why**: Demonstrate real-world usage patterns

**Structure**:
- Module docstring (12 lines)
- 6 demo functions (100 lines)
- Main orchestrator (20 lines)
- Entry point (2 lines)

**Total lines**: ~150

**Pattern**: Based on `examples/cache_subsystem_demo.py`

**Complexity**: Low (demonstration code)

---

#### `pattern_stack/__tests__/atoms/storage/test_public_api.py`
**Why**: Validate public API functionality

**Structure**:
- 9 test functions
- Mock-based tests using pytest-mock

**Total lines**: ~170

**Pattern**: Based on cache test patterns

**Complexity**: Low (standard unit tests)

---

#### `pattern_stack/__tests__/atoms/storage/test_atoms_integration.py`
**Why**: Validate atoms layer integration

**Structure**:
- 4 test functions
- Import validation tests

**Total lines**: ~45

**Pattern**: Integration test patterns

**Complexity**: Low (import checks)

### Files to Modify

**None** - This issue only creates new files. The `pattern_stack/atoms/__init__.py` does not need modification (storage is accessible via module import like cache).

## Testing Strategy

### Unit Tests (`test_public_api.py`)

**Coverage Target**: 95%+ (all convenience functions and imports)

**Test Cases**:

1. **Export Validation**
   - Test: All items in `__all__` are importable
   - Assert: No ImportError, all items resolve correctly

2. **Convenience Function Delegation** (5 tests)
   - Test: Each convenience function calls get_storage() and delegates
   - Mock: get_storage() returns mock StorageBase
   - Assert: Correct method called with correct arguments

3. **Metadata Handling**
   - Test: Metadata is passed through to upload
   - Assert: storage.upload() receives metadata parameter

4. **Async Validation**
   - Test: All convenience functions are coroutines
   - Assert: inspect.iscoroutinefunction() returns True

5. **Default Parameter Handling**
   - Test: storage_list() converts None prefix to empty string
   - Assert: storage.list_files() receives ""

### Integration Tests (`test_atoms_integration.py`)

**Test Cases**:

1. **Import Validation**
   - Test: Direct imports from pattern_stack.atoms.storage
   - Test: Module import via pattern_stack.atoms
   - Assert: All imports succeed

2. **Circular Import Detection**
   - Test: Importing storage doesn't cause circular imports
   - Assert: No ImportError raised

3. **Clean Loading**
   - Test: get_storage() initializes without errors
   - Assert: Storage instance is returned

### Manual Testing (`storage_subsystem_demo.py`)

**Validation Steps**:
1. Run demo with MinIO: `make services-up && uv run python examples/storage_subsystem_demo.py`
2. Verify all demos execute without errors
3. Verify uploaded files appear in MinIO
4. Verify error handling works correctly

## Dependencies

### Required (from sibling issues)

All these modules must be implemented by sibling issues before BE-159:

- **From BE-155**:
  - `pattern_stack.atoms.storage.base.StorageBase`
  - `pattern_stack.atoms.storage.schemas.UploadResult`
  - `pattern_stack.atoms.storage.schemas.FileMetadata`
  - `pattern_stack.atoms.storage.types` (if any types are exported)

- **From BE-156**:
  - `pattern_stack.atoms.storage.exceptions.StorageError`
  - `pattern_stack.atoms.storage.exceptions.BucketNotFoundError`
  - `pattern_stack.atoms.storage.exceptions.ObjectNotFoundError`
  - `pattern_stack.atoms.storage.exceptions.UploadError`
  - `pattern_stack.atoms.storage.exceptions.DownloadError`
  - `pattern_stack.atoms.storage.exceptions.ConnectionError`

- **From BE-157**:
  - Complete StorageBase implementation (presigned URLs, list_files)

- **From BE-158**:
  - `pattern_stack.atoms.storage.factory.get_storage`
  - `pattern_stack.atoms.storage.factory.reset_storage`

### Existing Dependencies

- `typing.TYPE_CHECKING`, `typing.Any`, `typing.BinaryIO`
- `from __future__ import annotations`
- `asyncio` (for demo)
- `pytest`, `pytest-asyncio`, `pytest-mock` (for tests)

### New Dependencies

**None** - All storage-specific dependencies (aioboto3) added by BE-155

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run unit tests
make test-unit

# Run integration tests
make test-integration

# Run tests with coverage
make test

# Verify 90%+ coverage on storage/__init__.py
pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack/atoms/storage --cov-report=term-missing

# Run type checking
make typecheck

# Verify no mypy errors in storage/__init__.py
mypy pattern_stack/atoms/storage/__init__.py

# Run linting
make lint

# Run architecture validation
make validate

# Verify storage imports work
python -c "from pattern_stack.atoms.storage import storage_upload, UploadResult; print('✓ Imports work')"

# Run storage demo (requires MinIO)
make services-up
uv run python examples/storage_subsystem_demo.py
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Import Order**: Import base and factory before defining convenience functions to avoid NameError

2. **Type Hints**: Use `from __future__ import annotations` at top to enable forward references

3. **Async Everywhere**: All convenience functions MUST be async (storage operations are I/O)

4. **Exception Imports**: Import all exception subclasses, not just StorageError

5. **Testing Dependencies**: Mock `pattern_stack.atoms.storage.get_storage` not `factory.get_storage`

6. **Sibling Issue Dependencies**: This issue MUST be implemented LAST after BE-155, BE-156, BE-157, BE-158 are complete

### Implementation Order

Critical: Follow this exact order:

1. **Wait for sibling issues**: Verify BE-155 through BE-158 are complete
2. **Create `__init__.py`**: Start with module structure
3. **Add imports**: Import from submodules
4. **Add convenience functions**: One at a time with docstrings
5. **Add `__all__`**: Complete export list
6. **Create tests**: Unit tests first, then integration
7. **Create demo**: Comprehensive examples
8. **Validate**: Run all validation commands

### Performance Considerations

- Convenience functions add minimal overhead (single function call)
- Singleton pattern in factory ensures one storage instance
- No caching needed in convenience functions (delegate to backend)

### Future Enhancements

Not in scope for this issue, but potential improvements:

- Decorator for automatic storage operations (like `@cached`)
- Batch upload/download functions
- Progress callbacks for large files
- Stream-based upload/download for memory efficiency
- Type stubs for better IDE autocomplete

## References

### Code References
- `pattern_stack/atoms/cache/__init__.py:1-81` - Complete public API structure
- `pattern_stack/atoms/cache/__init__.py:18-27` - Convenience function pattern
- `pattern_stack/atoms/cache/__init__.py:66-70` - Settings default helper
- `pattern_stack/atoms/cache/__init__.py:72-81` - `__all__` export list
- `pattern_stack/atoms/api/__init__.py:1-76` - Comprehensive exports pattern
- `pattern_stack/atoms/cache/base.py:1-101` - ABC structure
- `pattern_stack/atoms/cache/factory.py:1-65` - Factory pattern
- `examples/cache_subsystem_demo.py:1-132` - Demo structure
- `pattern_stack/__tests__/atoms/cache/test_factory.py` - Testing patterns

### Documentation
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Subsystem pattern
- `CLAUDE.md` - Project architecture and conventions
- Linear BE-154 - Parent epic context
- Linear BE-155, BE-156, BE-157, BE-158 - Sibling issue dependencies

## Estimated Effort

**Size**: Small

**Rationale**:
- Clear, established pattern to follow (cache subsystem)
- Simple delegation functions (no complex logic)
- Straightforward testing (mocks and imports)
- ~365 lines total across 4 files
- 4-6 hours of implementation time

**Breakdown**:
- `__init__.py`: 2 hours (careful attention to detail)
- Tests: 1.5 hours (straightforward mocks)
- Demo: 1 hour (copy-paste-modify from cache demo)
- Integration & validation: 1 hour

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Prerequisites**:
- ✅ All sibling issues (BE-155 through BE-158) must be completed first
- ✅ StorageBase, schemas, exceptions, factory must exist
- ✅ Storage subsystem must be functional

**Next Steps**:
1. Wait for BE-155, BE-156, BE-157, BE-158 to reach Done status
2. Run `/implement BE-159` to begin TDD implementation
3. Follow the 5-phase implementation plan
4. Validate with all commands in "Validation Commands" section
5. Create PR when all tests pass
