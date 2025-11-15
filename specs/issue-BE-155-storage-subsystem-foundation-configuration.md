# Feature: Storage Subsystem Foundation & Configuration

## Metadata
- **Issue**: `BE-155`
- **Epic**: `BE-154` (Storage Infrastructure Subsystem)
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15
- **Type**: Infrastructure Foundation

## Issue Context

### Problem Statement
Pattern Stack needs a pluggable storage subsystem for object/file storage (audio files, documents, images) similar to the existing cache subsystem. Currently, basic storage configuration exists in settings (`STORAGE_TYPE`, `STORAGE_LOCAL_PATH`, S3/GCS settings) but there is no:

1. **Storage Subsystem Infrastructure** - No `atoms/storage/` with backend abstraction
2. **Consistent API** - No `StorageBase` contract that all backends implement
3. **Factory Pattern** - No `get_storage()` singleton with backend selection
4. **Local Backend** - No development-friendly local filesystem backend
5. **Testing Foundation** - No contract tests ensuring all backends work consistently

This blocks future implementation of MinIO/S3 backends and prevents molecules/organisms from using file storage capabilities.

### Solution Approach
Create the **Storage Subsystem Foundation** following the Infrastructure Subsystem pattern established by `atoms/cache/`:

1. **Phase 0 (This Issue)**: Foundation & Configuration
   - Create `atoms/storage/` directory structure
   - Define `StorageBase` abstract contract
   - Implement `LocalStorageBackend` for development
   - Create factory with settings-based selection
   - Add comprehensive configuration to settings
   - Establish contract tests for backend validation

2. **Future Phases** (separate issues):
   - Phase 1: MinIO backend implementation
   - Phase 2: S3 backend implementation
   - Phase 3: Advanced features (presigned URLs, streaming, metadata)

This issue focuses ONLY on the foundation - the minimal structure needed for future backends.

### Success Criteria
- ✅ `atoms/storage/` subsystem created with proper structure
- ✅ `StorageBase` abstract contract defined with minimal required methods
- ✅ `LocalStorageBackend` fully implemented and tested
- ✅ `get_storage()` factory working with settings-based selection
- ✅ Settings configuration added with proper defaults
- ✅ Contract tests passing for LocalStorageBackend
- ✅ Public API documented and exported via `__init__.py`
- ✅ Health check support implemented
- ✅ Zero breaking changes to existing code

### User Impact
This provides the foundation for file storage capabilities across Pattern Stack, enabling:
- Molecules layer to implement file upload workflows
- Organisms layer to expose file upload APIs
- Seamless transition from local dev to production storage
- Future support for MinIO, S3, GCS backends

## Codebase Analysis

### Relevant Patterns

#### 1. Infrastructure Subsystem Pattern
From `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`:

```
atoms/{subsystem}/
├── __init__.py          # Public API exports
├── base.py              # Abstract base class
├── backends/            # Implementation variants
│   ├── __init__.py
│   ├── memory.py        # Simple implementation
│   └── redis.py         # Production implementation
├── factory.py           # Singleton factory
└── types.py             # Type definitions (optional)
```

**Storage should follow this exact pattern:**
```
atoms/storage/
├── __init__.py          # Export StorageBase, get_storage, reset_storage
├── base.py              # StorageBase abstract class
├── backends/
│   ├── __init__.py
│   └── local.py         # LocalStorageBackend (Phase 0)
├── factory.py           # get_storage() singleton
└── types.py             # Type definitions (optional)
```

#### 2. Cache Subsystem Implementation
From `pattern_stack/atoms/cache/base.py`:

```python
class CacheBase(ABC):
    """Abstract base class for cache implementations."""

    @abstractmethod
    async def get(self, key: str, namespace: str = "default") -> Any | None:
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if cache backend is healthy."""
        try:
            test_key = "__health_check__"
            test_value = {"status": "ok"}
            await self.set(test_key, test_value, ttl=1)
            result = await self.get(test_key)
            await self.delete(test_key)
            return result == test_value
        except Exception:
            return False
```

**Key principles to mirror:**
- Abstract base class with `@abstractmethod` decorators
- Async-first API (all methods are `async`)
- Health check support for monitoring
- Context manager support (`__aenter__`, `__aexit__`)
- Minimal surface area - only required operations

#### 3. Factory Pattern with Settings Integration
From `pattern_stack/atoms/cache/factory.py`:

```python
_cache_instance: CacheBase | None = None

def get_cache() -> CacheBase:
    """Get the configured cache instance (singleton)."""
    global _cache_instance

    if _cache_instance is None:
        settings = get_settings()
        backend = getattr(settings, "CACHE_BACKEND", "memory")

        if backend == "redis" and getattr(settings, "REDIS_URL", None):
            from .backends.redis import RedisCache
            _cache_instance = RedisCache(url=settings.REDIS_URL)
        else:
            from .backends.memory import MemoryCache
            _cache_instance = MemoryCache()

    return _cache_instance

def reset_cache() -> None:
    """Reset cache instance (primarily for testing)."""
    global _cache_instance
    _cache_instance = None
```

**Storage factory should follow same pattern:**
- Module-level singleton (`_storage_instance`)
- Settings-driven backend selection
- Lazy initialization
- `reset_storage()` for test isolation

#### 4. Contract Testing Pattern
From `pattern_stack/__tests__/atoms/cache/test_base_contract.py`:

```python
@pytest.fixture(params=["memory"])
def cache_backend(request: pytest.FixtureRequest) -> Any:
    if request.param == "memory":
        return MemoryCache(max_size=100, default_ttl=5)
    raise ValueError(f"Unknown backend: {request.param}")

@pytest.mark.asyncio
async def test_get_set_basic(cache_backend: Any) -> None:
    await cache_backend.set("k", "v", ttl=10, namespace="ns")
    v = await cache_backend.get("k", namespace="ns")
    assert v == "v"
```

**Storage contract tests should:**
- Use parametrized fixture for all backends
- Test core operations (upload, download, delete)
- Test edge cases (missing files, invalid paths)
- Test health checks
- Enable easy addition of new backends

### Similar Implementations

#### Existing Storage Configuration
From `pattern_stack/atoms/config/settings.py:208-223`:

```python
# File Storage Configuration
STORAGE_TYPE: Literal["local", "s3", "gcs"] = "local"
STORAGE_LOCAL_PATH: Path = Field(
    default=Path("./storage"), description="Local storage path"
)

# AWS S3 Configuration (Optional)
AWS_ACCESS_KEY_ID: str | None = None
AWS_SECRET_ACCESS_KEY: str | None = None
AWS_REGION: str = "us-east-1"
AWS_S3_BUCKET: str | None = None
AWS_S3_ENDPOINT_URL: AnyHttpUrl | None = None

# Google Cloud Storage Configuration (Optional)
GCS_BUCKET: str | None = None
GCS_CREDENTIALS_PATH: Path | None = None
```

**Refinement needed:**
- Rename `STORAGE_TYPE` → `STORAGE_BACKEND` (consistent with cache)
- Add `STORAGE_NAMESPACE_DEFAULT` for path prefixing
- Add `STORAGE_MAX_FILE_SIZE` for validation
- Keep S3/GCS settings for future phases

#### Planned Storage Architecture
From `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md:77-316`:

Comprehensive design for storage subsystem including:
- `StorageBackend` Protocol with upload/download/delete/get_url
- `LocalStorageBackend` with aiofiles
- `MinIOStorageBackend` with minio client (future)
- Factory function with settings integration

**Use as reference but simplify for Phase 0:**
- Focus on core operations only
- Skip presigned URLs (Phase 3 feature)
- Skip streaming optimizations initially
- Keep interface simple and extensible

### Architectural Constraints

#### 1. Atomic Architecture Boundaries
From `CLAUDE.md`:
- **Atoms** can only import from other atoms (preferably `shared/`)
- Storage is an **Infrastructure Subsystem** within atoms
- Cannot depend on features, molecules, or organisms

#### 2. Progressive Enhancement Philosophy
From `docs/FIELD_ABSTRACTION.md`:
- Start simple, add complexity as needed
- Minimal API initially, extend later
- Clear upgrade path for advanced features

#### 3. Framework Philosophy
From `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`:
- **Phase 0**: Abstraction (structure + single backend)
- **Phase 1**: Production backend (MinIO/S3)
- **Phase 2**: Advanced features (streaming, metadata)
- **Phase 3**: Ecosystem integration (monitoring, plugins)

**This issue is Phase 0 only**

## Implementation Plan

### Phase 1: Foundation Structure
**Why**: Establish directory structure and base abstractions

**Tasks**:
1. Create directory structure
   - Directory: `pattern_stack/atoms/storage/`
   - Files: `__init__.py`, `base.py`, `factory.py`, `types.py`
   - Directory: `pattern_stack/atoms/storage/backends/`
   - Files: `backends/__init__.py`, `backends/local.py`
   - Directory: `pattern_stack/__tests__/atoms/storage/`
   - Files: `test_base_contract.py`, `test_local_backend.py`, `test_factory.py`

2. Define `StorageBase` abstract contract
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Create abstract base class with core methods
   - Pattern: Mirror `CacheBase` structure

3. Define type definitions
   - File: `pattern_stack/atoms/storage/types.py`
   - Action: Create type hints for file operations
   - Pattern: Similar to `cache/types.py`

### Phase 2: Local Backend Implementation
**Why**: Provide development-ready storage backend

**Tasks**:
1. Implement `LocalStorageBackend`
   - File: `pattern_stack/atoms/storage/backends/local.py`
   - Action: Create filesystem-based storage using `aiofiles`
   - Reference: `ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md:112-151`

2. Add health check support
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Implement `health_check()` method
   - Pattern: Same as `CacheBase.health_check()`

3. Add context manager support
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Implement `__aenter__` and `__aexit__`
   - Pattern: Same as `CacheBase` context manager

### Phase 3: Factory & Configuration
**Why**: Enable settings-driven backend selection

**Tasks**:
1. Create storage factory
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Implement `get_storage()` and `reset_storage()`
   - Pattern: Mirror `cache/factory.py` exactly

2. Update settings configuration
   - File: `pattern_stack/atoms/config/settings.py`
   - Action: Add storage subsystem settings
   - Pattern: Follow cache settings structure

3. Create public API
   - File: `pattern_stack/atoms/storage/__init__.py`
   - Action: Export `StorageBase`, `get_storage`, `reset_storage`
   - Pattern: Same exports as `cache/__init__.py`

### Phase 4: Testing
**Why**: Ensure reliability and establish contract for future backends

**Tasks**:
1. Create contract tests
   - File: `pattern_stack/__tests__/atoms/storage/test_base_contract.py`
   - Action: Parametrized tests for all backends
   - Pattern: Mirror `cache/test_base_contract.py`

2. Test local backend
   - File: `pattern_stack/__tests__/atoms/storage/test_local_backend.py`
   - Action: Test filesystem operations, cleanup, errors
   - Coverage: ≥80% (atoms minimum)

3. Test factory
   - File: `pattern_stack/__tests__/atoms/storage/test_factory.py`
   - Action: Test backend selection, singleton, reset
   - Pattern: Same as `cache/test_factory.py`

## Detailed Task Breakdown

### Task 1: Create StorageBase Abstract Contract

**File**: `pattern_stack/atoms/storage/base.py`

**Action**: Define abstract base class with minimal required operations

**Implementation Guidance**:
```python
"""Abstract base contract for storage backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import TYPE_CHECKING, Any, BinaryIO, Self

if TYPE_CHECKING:
    from types import TracebackType


class StorageBase(ABC):
    """Abstract base class for storage implementations.

    All storage backends must implement these core operations:
    - upload: Store file and return path/URL
    - download: Retrieve file as bytes
    - delete: Remove file
    - exists: Check if file exists
    - health_check: Verify backend is operational
    """

    @abstractmethod
    async def upload(
        self,
        file: BinaryIO | bytes,
        path: str,
        content_type: str | None = None,
        namespace: str = "default",
    ) -> str:
        """Upload file to storage.

        Args:
            file: File object or raw bytes to upload
            path: Relative path within namespace (e.g., "activities/audio.wav")
            content_type: MIME type (e.g., "audio/wav")
            namespace: Storage namespace/bucket (default: "default")

        Returns:
            Storage path or URL to access the file

        Raises:
            ValueError: If path is invalid
            IOError: If upload fails
        """
        raise NotImplementedError

    @abstractmethod
    async def download(self, path: str) -> bytes:
        """Download file from storage.

        Args:
            path: Full storage path or URL returned from upload()

        Returns:
            File contents as bytes

        Raises:
            FileNotFoundError: If file doesn't exist
            IOError: If download fails
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, path: str) -> bool:
        """Delete file from storage.

        Args:
            path: Full storage path or URL

        Returns:
            True if deleted, False if file didn't exist

        Raises:
            IOError: If deletion fails
        """
        raise NotImplementedError

    @abstractmethod
    async def exists(self, path: str) -> bool:
        """Check if file exists in storage.

        Args:
            path: Full storage path or URL

        Returns:
            True if file exists, False otherwise
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if storage backend is healthy and accessible.

        Returns:
            True if storage is operational, False otherwise.
        """
        try:
            # Default implementation: try a write/read/delete cycle
            test_path = "__health_check__.txt"
            test_data = b"health_check"

            path = await self.upload(test_data, test_path, namespace="__system__")
            result = await self.download(path)
            await self.delete(path)

            return result == test_data
        except Exception:
            return False

    async def __aenter__(self) -> Self:
        """Enter async context manager."""
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager.

        Default implementation does nothing. Subclasses can override
        to perform cleanup (e.g., close connections, cleanup temp files).
        """
```

**Reference**: `pattern_stack/atoms/cache/base.py`

**Tests**: Contract tests will validate all methods

### Task 2: Implement LocalStorageBackend

**File**: `pattern_stack/atoms/storage/backends/local.py`

**Action**: Create filesystem-based storage for development

**Implementation Guidance**:
```python
"""Local filesystem storage backend for development."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import TYPE_CHECKING, BinaryIO

import aiofiles
import aiofiles.os

if TYPE_CHECKING:
    from types import TracebackType

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.shared.logging import get_logger

logger = get_logger(__name__)


class LocalStorageBackend(StorageBase):
    """Local filesystem storage implementation.

    Stores files on local disk. Suitable for:
    - Development
    - Testing
    - Single-server deployments
    - Fallback when remote storage unavailable
    """

    def __init__(
        self,
        base_path: Path | str = "./storage",
        create_dirs: bool = True,
    ) -> None:
        """Initialize local storage backend.

        Args:
            base_path: Root directory for file storage
            create_dirs: Automatically create directories as needed
        """
        self.base_path = Path(base_path)
        self.create_dirs = create_dirs

        if create_dirs:
            self.base_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Local storage initialized at {self.base_path}")

    def _make_path(self, path: str, namespace: str) -> Path:
        """Convert storage path to absolute filesystem path.

        Args:
            path: Relative path (e.g., "activities/audio.wav")
            namespace: Storage namespace

        Returns:
            Absolute path on filesystem
        """
        # Normalize path separators and remove leading slashes
        clean_path = path.replace("\\", "/").lstrip("/")

        # Combine: base_path / namespace / clean_path
        full_path = self.base_path / namespace / clean_path

        # Security: Ensure path is within base_path
        try:
            full_path.resolve().relative_to(self.base_path.resolve())
        except ValueError as exc:
            raise ValueError(f"Path traversal detected: {path}") from exc

        return full_path

    async def upload(
        self,
        file: BinaryIO | bytes,
        path: str,
        content_type: str | None = None,
        namespace: str = "default",
    ) -> str:
        """Upload file to local filesystem."""
        full_path = self._make_path(path, namespace)

        # Create parent directories if needed
        if self.create_dirs:
            full_path.parent.mkdir(parents=True, exist_ok=True)

        # Write file
        if isinstance(file, bytes):
            data = file
        else:
            # Read from file object
            if hasattr(file, 'read'):
                data = file.read()
                if isinstance(data, str):
                    data = data.encode()
            else:
                raise TypeError(f"Unsupported file type: {type(file)}")

        async with aiofiles.open(full_path, "wb") as f:
            await f.write(data)

        logger.debug(f"Uploaded {len(data)} bytes to {full_path}")

        # Return file:// URL
        return f"file://{full_path}"

    async def download(self, path: str) -> bytes:
        """Download file from local filesystem."""
        # Handle file:// URLs
        if path.startswith("file://"):
            file_path = Path(path[7:])
        else:
            file_path = Path(path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        async with aiofiles.open(file_path, "rb") as f:
            data = await f.read()

        logger.debug(f"Downloaded {len(data)} bytes from {file_path}")
        return data

    async def delete(self, path: str) -> bool:
        """Delete file from local filesystem."""
        # Handle file:// URLs
        if path.startswith("file://"):
            file_path = Path(path[7:])
        else:
            file_path = Path(path)

        if not file_path.exists():
            return False

        await aiofiles.os.remove(file_path)
        logger.debug(f"Deleted {file_path}")
        return True

    async def exists(self, path: str) -> bool:
        """Check if file exists on local filesystem."""
        # Handle file:// URLs
        if path.startswith("file://"):
            file_path = Path(path[7:])
        else:
            file_path = Path(path)

        return file_path.exists()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Cleanup temp files on context exit."""
        # No persistent connections to close for local storage
        # Could add temp file cleanup here if needed
        pass
```

**Dependencies**:
- Add `aiofiles` to project dependencies
- Already async-ready

**Tests**: Upload, download, delete, path traversal security

### Task 3: Create Storage Factory

**File**: `pattern_stack/atoms/storage/factory.py`

**Action**: Implement settings-driven singleton factory

**Implementation Guidance**:
```python
"""Factory for selecting and configuring the storage backend."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    from pattern_stack.atoms.storage.base import StorageBase

logger = get_logger(__name__)

_storage_instance: StorageBase | None = None


def get_storage() -> StorageBase:
    """Get the configured storage instance (singleton).

    Returns:
        Configured storage backend instance

    Raises:
        RuntimeError: If backend is configured but not available
    """
    global _storage_instance

    if _storage_instance is None:
        settings = get_settings()
        backend = getattr(settings, "STORAGE_BACKEND", "local")

        logger.info(f"Initializing storage backend: {backend}")

        if backend == "local":
            from pattern_stack.atoms.storage.backends.local import LocalStorageBackend

            _storage_instance = LocalStorageBackend(
                base_path=getattr(settings, "STORAGE_LOCAL_PATH", "./storage"),
                create_dirs=True,
            )

        elif backend == "minio":
            # Future: MinIO backend (Phase 1)
            raise NotImplementedError(
                "MinIO backend not yet implemented. Use 'local' for development."
            )

        elif backend == "s3":
            # Future: S3 backend (Phase 2)
            raise NotImplementedError(
                "S3 backend not yet implemented. Use 'local' for development."
            )

        else:
            raise ValueError(f"Unknown storage backend: {backend}")

        logger.info("Storage backend initialized successfully")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing).

    This clears the singleton, forcing a new instance
    to be created on next get_storage() call.
    """
    global _storage_instance
    _storage_instance = None
```

**Reference**: `pattern_stack/atoms/cache/factory.py`

**Tests**: Backend selection, singleton behavior, reset

### Task 4: Update Settings Configuration

**File**: `pattern_stack/atoms/config/settings.py`

**Action**: Add storage subsystem settings

**Implementation Guidance**:
```python
# Add after Cache Configuration section (around line 200)

# ========== Storage Subsystem Configuration ==========
STORAGE_BACKEND: Literal["local", "minio", "s3"] = Field(
    default="local",
    description="Storage backend type: local (dev), minio (prod), s3 (cloud)"
)
STORAGE_LOCAL_PATH: Path = Field(
    default=Path("./storage"),
    description="Local storage root directory (for local backend)"
)
STORAGE_NAMESPACE_DEFAULT: str = Field(
    default="default",
    description="Default storage namespace/bucket"
)
STORAGE_MAX_FILE_SIZE: int = Field(
    default=500_000_000,  # 500MB
    description="Maximum file size in bytes (500MB default)"
)

# MinIO Configuration (for future minio backend)
MINIO_ENDPOINT: str = Field(
    default="localhost:9000",
    description="MinIO server endpoint (host:port)"
)
MINIO_ACCESS_KEY: str = Field(
    default="minioadmin",
    description="MinIO access key"
)
MINIO_SECRET_KEY: str = Field(
    default="minioadmin",
    description="MinIO secret key"
)
MINIO_BUCKET: str = Field(
    default="pattern-stack",
    description="Default MinIO bucket name"
)
MINIO_SECURE: bool = Field(
    default=False,
    description="Use HTTPS for MinIO connections (True for production)"
)

# Keep existing S3/GCS settings for future phases
# (Lines 214-223 already exist, no changes needed)
```

**Changes**:
- Rename `STORAGE_TYPE` → `STORAGE_BACKEND` for consistency
- Add `STORAGE_NAMESPACE_DEFAULT` for multi-tenancy
- Add `STORAGE_MAX_FILE_SIZE` for validation
- Add MinIO settings (for Phase 1)
- Keep S3/GCS settings (for Phase 2)

**Tests**: Settings validation, default values

### Task 5: Create Public API

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Export public API

**Implementation Guidance**:
```python
"""Storage subsystem - provides file/object storage with swappable backends.

Public API:
- StorageBase: abstract contract for storage backends
- get_storage(): obtain the configured storage instance (singleton)
- reset_storage(): reset the singleton (primarily for tests)
"""

from __future__ import annotations

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.factory import get_storage, reset_storage

__all__ = [
    "StorageBase",
    "get_storage",
    "reset_storage",
]
```

**Reference**: `pattern_stack/atoms/cache/__init__.py`

**Tests**: Import validation

### Task 6: Create Contract Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_base_contract.py`

**Action**: Parametrized tests for all storage backends

**Implementation Guidance**:
```python
"""Contract tests for StorageBase implementations.

Parametrized over all implemented backends. For Phase 0: local only.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from pattern_stack.atoms.storage.backends.local import LocalStorageBackend


@pytest.fixture(params=["local"])
def storage_backend(request: pytest.FixtureRequest, tmp_path: Path) -> Any:
    """Parametrized fixture for testing all storage backends."""
    if request.param == "local":
        return LocalStorageBackend(base_path=tmp_path, create_dirs=True)
    raise ValueError(f"Unknown backend: {request.param}")


@pytest.mark.asyncio
async def test_upload_download_basic(storage_backend: Any) -> None:
    """Test basic upload and download."""
    test_data = b"Hello, storage!"

    # Upload
    path = await storage_backend.upload(
        test_data,
        "test/file.txt",
        content_type="text/plain",
        namespace="test"
    )

    assert path is not None

    # Download
    downloaded = await storage_backend.download(path)
    assert downloaded == test_data


@pytest.mark.asyncio
async def test_delete(storage_backend: Any) -> None:
    """Test file deletion."""
    test_data = b"Delete me"

    path = await storage_backend.upload(test_data, "delete/file.txt")

    # Verify exists
    assert await storage_backend.exists(path) is True

    # Delete
    deleted = await storage_backend.delete(path)
    assert deleted is True

    # Verify gone
    assert await storage_backend.exists(path) is False


@pytest.mark.asyncio
async def test_delete_nonexistent(storage_backend: Any) -> None:
    """Test deleting nonexistent file returns False."""
    result = await storage_backend.delete("nonexistent/file.txt")
    assert result is False


@pytest.mark.asyncio
async def test_exists(storage_backend: Any) -> None:
    """Test file existence check."""
    test_data = b"Exists check"

    # Should not exist initially
    assert await storage_backend.exists("exists/file.txt") is False

    # Upload
    path = await storage_backend.upload(test_data, "exists/file.txt")

    # Should exist now
    assert await storage_backend.exists(path) is True


@pytest.mark.asyncio
async def test_health_check(storage_backend: Any) -> None:
    """Test health check succeeds."""
    healthy = await storage_backend.health_check()
    assert healthy is True


@pytest.mark.asyncio
async def test_async_context_manager(storage_backend: Any) -> None:
    """Test storage works as async context manager."""
    test_data = b"Context test"

    async with storage_backend as storage:
        path = await storage.upload(test_data, "context/file.txt")
        downloaded = await storage.download(path)
        assert downloaded == test_data


@pytest.mark.asyncio
async def test_namespaces_isolated(storage_backend: Any) -> None:
    """Test namespaces are isolated."""
    test_data_a = b"Namespace A"
    test_data_b = b"Namespace B"

    # Upload same filename to different namespaces
    path_a = await storage_backend.upload(
        test_data_a, "file.txt", namespace="namespace_a"
    )
    path_b = await storage_backend.upload(
        test_data_b, "file.txt", namespace="namespace_b"
    )

    # Paths should be different
    assert path_a != path_b

    # Downloaded content should match respective uploads
    assert await storage_backend.download(path_a) == test_data_a
    assert await storage_backend.download(path_b) == test_data_b


@pytest.mark.asyncio
async def test_upload_with_file_object(storage_backend: Any, tmp_path: Path) -> None:
    """Test upload with file object (not just bytes)."""
    test_file = tmp_path / "upload_test.txt"
    test_file.write_text("File object upload")

    with open(test_file, "rb") as f:
        path = await storage_backend.upload(f, "fileobj/test.txt")

    downloaded = await storage_backend.download(path)
    assert downloaded == b"File object upload"
```

**Reference**: `pattern_stack/__tests__/atoms/cache/test_base_contract.py`

**Coverage**: All core operations, edge cases, namespaces

### Task 7: Test Local Backend Specific Features

**File**: `pattern_stack/__tests__/atoms/storage/test_local_backend.py`

**Action**: Test local backend implementation details

**Implementation Guidance**:
```python
"""Tests specific to LocalStorageBackend implementation."""

from __future__ import annotations

from pathlib import Path

import pytest

from pattern_stack.atoms.storage.backends.local import LocalStorageBackend


@pytest.mark.asyncio
async def test_creates_base_directory(tmp_path: Path) -> None:
    """Test that base directory is created."""
    storage_path = tmp_path / "storage"

    # Directory should not exist initially
    assert not storage_path.exists()

    # Create backend with create_dirs=True
    backend = LocalStorageBackend(base_path=storage_path, create_dirs=True)

    # Directory should be created
    assert storage_path.exists()
    assert storage_path.is_dir()


@pytest.mark.asyncio
async def test_creates_namespace_directories(tmp_path: Path) -> None:
    """Test that namespace directories are created."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    await backend.upload(b"test", "file.txt", namespace="my-namespace")

    namespace_dir = tmp_path / "my-namespace"
    assert namespace_dir.exists()
    assert namespace_dir.is_dir()


@pytest.mark.asyncio
async def test_creates_nested_directories(tmp_path: Path) -> None:
    """Test that nested path directories are created."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    await backend.upload(b"test", "a/b/c/file.txt", namespace="test")

    nested_dir = tmp_path / "test" / "a" / "b" / "c"
    assert nested_dir.exists()
    assert (nested_dir / "file.txt").exists()


@pytest.mark.asyncio
async def test_path_traversal_prevention(tmp_path: Path) -> None:
    """Test that path traversal attacks are prevented."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    with pytest.raises(ValueError, match="Path traversal detected"):
        await backend.upload(b"bad", "../../../etc/passwd", namespace="test")


@pytest.mark.asyncio
async def test_file_url_format(tmp_path: Path) -> None:
    """Test that upload returns file:// URL."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    path = await backend.upload(b"test", "file.txt", namespace="test")

    assert path.startswith("file://")
    assert "file.txt" in path


@pytest.mark.asyncio
async def test_download_handles_file_urls(tmp_path: Path) -> None:
    """Test that download handles file:// URLs."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    # Upload and get file:// URL
    path = await backend.upload(b"test data", "file.txt", namespace="test")

    # Download using file:// URL
    data = await backend.download(path)
    assert data == b"test data"


@pytest.mark.asyncio
async def test_download_handles_regular_paths(tmp_path: Path) -> None:
    """Test that download handles regular filesystem paths."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    # Upload
    path = await backend.upload(b"test", "file.txt", namespace="test")

    # Strip file:// prefix
    file_path = path.replace("file://", "")

    # Download using raw path
    data = await backend.download(file_path)
    assert data == b"test"


@pytest.mark.asyncio
async def test_download_nonexistent_raises(tmp_path: Path) -> None:
    """Test that downloading nonexistent file raises FileNotFoundError."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    with pytest.raises(FileNotFoundError):
        await backend.download("nonexistent/file.txt")


@pytest.mark.asyncio
async def test_upload_large_file(tmp_path: Path) -> None:
    """Test uploading larger files (1MB)."""
    backend = LocalStorageBackend(base_path=tmp_path, create_dirs=True)

    # Create 1MB of data
    large_data = b"x" * (1024 * 1024)

    path = await backend.upload(large_data, "large.bin", namespace="test")
    downloaded = await backend.download(path)

    assert len(downloaded) == 1024 * 1024
    assert downloaded == large_data
```

**Coverage**: ≥80% (atoms minimum)

### Task 8: Test Factory

**File**: `pattern_stack/__tests__/atoms/storage/test_factory.py`

**Action**: Test factory backend selection and singleton behavior

**Implementation Guidance**:
```python
"""Tests for storage factory."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from pattern_stack.atoms.storage import get_storage, reset_storage
from pattern_stack.atoms.storage.backends.local import LocalStorageBackend


@pytest.fixture(autouse=True)
def reset_singleton() -> None:
    """Reset storage singleton before each test."""
    reset_storage()
    yield
    reset_storage()


def test_get_storage_returns_singleton(tmp_path: Path) -> None:
    """Test that get_storage() returns same instance."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "local"
        mock_settings.return_value.STORAGE_LOCAL_PATH = tmp_path

        storage1 = get_storage()
        storage2 = get_storage()

        assert storage1 is storage2


def test_get_storage_local_backend(tmp_path: Path) -> None:
    """Test that local backend is selected correctly."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "local"
        mock_settings.return_value.STORAGE_LOCAL_PATH = tmp_path

        storage = get_storage()

        assert isinstance(storage, LocalStorageBackend)


def test_get_storage_minio_not_implemented() -> None:
    """Test that minio backend raises NotImplementedError."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "minio"

        with pytest.raises(NotImplementedError, match="MinIO backend not yet implemented"):
            get_storage()


def test_get_storage_s3_not_implemented() -> None:
    """Test that s3 backend raises NotImplementedError."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "s3"

        with pytest.raises(NotImplementedError, match="S3 backend not yet implemented"):
            get_storage()


def test_get_storage_unknown_backend_raises() -> None:
    """Test that unknown backend raises ValueError."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "unknown"

        with pytest.raises(ValueError, match="Unknown storage backend"):
            get_storage()


def test_reset_storage_clears_singleton(tmp_path: Path) -> None:
    """Test that reset_storage() clears the singleton."""
    with patch("pattern_stack.atoms.config.settings.get_settings") as mock_settings:
        mock_settings.return_value.STORAGE_BACKEND = "local"
        mock_settings.return_value.STORAGE_LOCAL_PATH = tmp_path

        # Get instance
        storage1 = get_storage()

        # Reset
        reset_storage()

        # Get new instance
        storage2 = get_storage()

        # Should be different instances
        assert storage1 is not storage2
```

**Coverage**: All factory paths, error cases

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Public API exports

**Structure**:
```python
from .base import StorageBase
from .factory import get_storage, reset_storage

__all__ = ["StorageBase", "get_storage", "reset_storage"]
```

**Lines**: ~10
**Complexity**: Low

#### `pattern_stack/atoms/storage/base.py`
**Why**: Abstract contract for all backends

**Structure**:
- `StorageBase` ABC with abstract methods
- `upload()`, `download()`, `delete()`, `exists()`
- `health_check()` with default implementation
- Context manager support

**Lines**: ~120
**Complexity**: Medium

#### `pattern_stack/atoms/storage/types.py`
**Why**: Type definitions for storage operations

**Structure**:
```python
from __future__ import annotations
from typing import TypeVar, Protocol

# Future: Add storage-specific types as needed
```

**Lines**: ~20
**Complexity**: Low

#### `pattern_stack/atoms/storage/factory.py`
**Why**: Singleton factory with settings integration

**Structure**:
- `_storage_instance` module variable
- `get_storage()` with backend selection
- `reset_storage()` for testing

**Lines**: ~60
**Complexity**: Low

#### `pattern_stack/atoms/storage/backends/__init__.py`
**Why**: Backends package marker

**Structure**: Empty (or imports)

**Lines**: ~5
**Complexity**: Low

#### `pattern_stack/atoms/storage/backends/local.py`
**Why**: Local filesystem storage implementation

**Structure**:
- `LocalStorageBackend` class
- Path construction and security
- aiofiles integration
- file:// URL handling

**Lines**: ~180
**Complexity**: Medium

### Files to Modify

#### `pattern_stack/atoms/config/settings.py`
**Why**: Add storage subsystem configuration

**Changes**:
- Rename `STORAGE_TYPE` → `STORAGE_BACKEND`
- Add `STORAGE_NAMESPACE_DEFAULT`
- Add `STORAGE_MAX_FILE_SIZE`
- Add MinIO configuration fields
- Keep existing S3/GCS settings

**Lines affected**: ~40
**Complexity**: Low

#### `pyproject.toml`
**Why**: Add `aiofiles` dependency

**Changes**:
- Add `aiofiles = "^24.1.0"` to dependencies

**Lines affected**: ~2
**Complexity**: Low

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_local_backend.py`

**Test Cases**:
1. **Directory creation**
   - Setup: Create backend with nonexistent path
   - Action: Initialize backend
   - Assert: Base directory created

2. **Nested directory creation**
   - Setup: Upload with nested path (a/b/c/file.txt)
   - Action: Perform upload
   - Assert: All parent directories created

3. **Path traversal prevention**
   - Setup: Attempt upload with ../../../etc/passwd
   - Action: Call upload
   - Assert: ValueError raised

4. **File URL handling**
   - Setup: Upload file
   - Action: Get returned path
   - Assert: Starts with file://

5. **Large file handling**
   - Setup: Create 1MB data
   - Action: Upload and download
   - Assert: Content matches

### Contract Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_base_contract.py`

**Test Cases**:
1. **Upload/download cycle**
   - Setup: bytes data
   - Action: Upload then download
   - Assert: Downloaded data matches uploaded

2. **Delete existing file**
   - Setup: Upload file
   - Action: Delete
   - Assert: Returns True, file gone

3. **Delete nonexistent file**
   - Setup: No file
   - Action: Delete
   - Assert: Returns False

4. **Exists check**
   - Setup: Upload file
   - Action: Check exists before and after
   - Assert: False → True

5. **Health check**
   - Setup: Backend initialized
   - Action: Call health_check()
   - Assert: Returns True

6. **Namespaces isolated**
   - Setup: Upload same filename to different namespaces
   - Action: Download both
   - Assert: Content matches respective uploads

7. **Context manager**
   - Setup: Use async with
   - Action: Perform operations
   - Assert: All operations work

### Integration Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_factory.py`

**Test Cases**:
1. **Singleton behavior**
   - Setup: Call get_storage() twice
   - Action: Compare instances
   - Assert: Same object returned

2. **Local backend selection**
   - Setup: Settings with STORAGE_BACKEND="local"
   - Action: Call get_storage()
   - Assert: LocalStorageBackend returned

3. **Reset clears singleton**
   - Setup: Get instance, reset, get again
   - Action: Compare instances
   - Assert: Different objects

4. **Unknown backend raises**
   - Setup: Settings with invalid backend
   - Action: Call get_storage()
   - Assert: ValueError raised

5. **Future backends not implemented**
   - Setup: Settings with minio/s3
   - Action: Call get_storage()
   - Assert: NotImplementedError raised

## Dependencies

### Existing Dependencies Used
- `pydantic-settings`: Settings management
- `pytest`: Testing framework
- `pytest-asyncio`: Async test support

### New Dependencies Needed
- `aiofiles>=24.1.0`: Async file operations
  - Installation: Already in many async projects
  - Why: Required for async file I/O in LocalStorageBackend

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all storage tests
pytest pattern_stack/__tests__/atoms/storage/ -v

# Run with coverage (minimum 80%)
pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack/atoms/storage --cov-report=term-missing --cov-fail-under=80

# Run type checking
mypy pattern_stack/atoms/storage/

# Run linting
ruff check pattern_stack/atoms/storage/

# Run formatting check
ruff format --check pattern_stack/atoms/storage/

# Run all quality checks
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Path Security**: Always validate paths to prevent traversal attacks
   - Use `Path.resolve().relative_to()` to ensure paths stay within base
   - Normalize separators and remove leading slashes

2. **File URL Handling**: Consistently handle file:// URLs
   - Upload returns `file://` URLs
   - Download/delete/exists must accept both formats

3. **Async File Operations**: Use `aiofiles` consistently
   - Never use blocking `open()` or `Path.read_bytes()`
   - Always `await` file operations

4. **Namespace Isolation**: Ensure namespaces don't leak
   - Test same filename in different namespaces
   - Verify paths are truly isolated

5. **Cleanup**: No persistent connections for local backend
   - Context manager exit can be minimal
   - Future backends (MinIO/S3) will need proper cleanup

### Performance Considerations

**Phase 0 (Local Backend)**:
- Performance is excellent for small/medium files (<100MB)
- Larger files benefit from streaming (Phase 3 enhancement)
- No network overhead for local development

**Future Phases**:
- MinIO/S3 backends will need connection pooling
- Streaming uploads/downloads for large files
- Presigned URLs for direct client uploads

### Security Considerations

1. **Path Traversal**: Prevented by `_make_path()` validation
2. **File Size Limits**: Enforced by settings (STORAGE_MAX_FILE_SIZE)
3. **Access Control**: Future enhancement (presigned URLs, IAM)
4. **Content Type**: Validated but not enforced in Phase 0

### Future Enhancements

**Phase 1: MinIO Backend** (BE-156)
- Implement `MinIOStorageBackend`
- Connection pooling
- Bucket management
- Integration tests with real MinIO

**Phase 2: S3 Backend** (BE-157)
- Implement `S3StorageBackend`
- AWS SDK integration
- IAM role support
- Presigned URL generation

**Phase 3: Advanced Features** (BE-158)
- Streaming uploads/downloads
- Multipart uploads for large files
- Metadata storage and retrieval
- Content type detection
- File versioning

## References

### Code References
- `pattern_stack/atoms/cache/` - Reference subsystem implementation
- `pattern_stack/atoms/cache/base.py:19-101` - Abstract base pattern
- `pattern_stack/atoms/cache/factory.py:23-59` - Factory pattern
- `pattern_stack/atoms/cache/backends/memory.py` - Backend implementation example
- `pattern_stack/__tests__/atoms/cache/test_base_contract.py` - Contract test pattern

### Documentation
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Subsystem architecture
- `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md:77-316` - Storage design
- `CLAUDE.md:82-100` - Atomic Architecture principles
- `docs/FIELD_ABSTRACTION.md` - Progressive enhancement philosophy

## Estimated Effort

**Phase 0 (This Issue)**: Medium (8-12 hours)

### Time Breakdown:
- Foundation structure (1-2 hours)
  - Create directory structure
  - Define StorageBase contract
  - Create types module

- Local backend implementation (3-4 hours)
  - Implement LocalStorageBackend
  - Add path security
  - File URL handling
  - Context manager support

- Factory & configuration (1-2 hours)
  - Create factory
  - Update settings
  - Public API exports

- Testing (3-4 hours)
  - Contract tests
  - Local backend tests
  - Factory tests
  - Achieve 80%+ coverage

**Total**: 8-12 hours (1-1.5 days)

## Ready for Implementation

This spec is complete and ready for TDD implementation following Pattern Stack's `/implement` workflow.

### Implementation Checklist:
- [ ] Create directory structure
- [ ] Define `StorageBase` abstract contract
- [ ] Implement `LocalStorageBackend`
- [ ] Create factory with singleton
- [ ] Update settings configuration
- [ ] Create public API exports
- [ ] Write contract tests
- [ ] Write local backend tests
- [ ] Write factory tests
- [ ] Achieve 80%+ test coverage
- [ ] Pass all quality gates (lint, type-check, tests)
- [ ] Update INFRASTRUCTURE-SUBSYSTEMS.md with implementation status

### Next Steps After BE-155:
1. **BE-156**: MinIO Backend Implementation (Phase 1)
2. **BE-157**: S3 Backend Implementation (Phase 2)
3. **BE-158**: Advanced Features (streaming, metadata, versioning)
4. **BE-159**: Molecules Integration (file upload workflows)
