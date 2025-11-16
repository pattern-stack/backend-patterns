# Feature: Storage Subsystem Foundation & Configuration

## Metadata
- **Issue**: `BE-155`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T02:21:00Z
- **Session**: `2025-11-15_generate-spec_be-155_c515a8`

## Issue Context

### Problem Statement
Pattern Stack currently lacks a standardized storage infrastructure for handling file uploads, downloads, and object storage operations. Applications need a clean, type-safe interface to interact with object storage systems (AWS S3, MinIO, etc.) with support for multiple storage backends selected via configuration. This foundation task creates the abstract interface, configuration layer, and Pydantic schemas that will enable swappable storage backend implementations.

### Solution Approach
Following the proven infrastructure subsystem pattern (established by `atoms/cache/`), create a new `atoms/storage/` subsystem with:
1. **Abstract Base Class** (`StorageBase`) defining the contract all backends must implement
2. **Pydantic Schemas** for structured data (upload results, file metadata, bucket configuration)
3. **Configuration Class** (`StorageSettings`) extending BaseSettings for environment-based config
4. **Type Definitions** for type safety across the subsystem
5. **Directory Structure** mirroring the cache subsystem pattern
6. **Dependencies** adding aioboto3 for async S3/MinIO operations

This foundation enables future backend implementations (S3, MinIO, local filesystem) without changing the public API.

### Success Criteria
- Directory structure created under `pattern_stack/atoms/storage/`
- `StorageBase` ABC with all required abstract methods defined
- Pydantic schemas validated and tested (UploadResult, FileMetadata, BucketConfig)
- `StorageSettings` with bucket mappings configured
- Dependencies added to pyproject.toml
- Unit tests passing with 90%+ coverage
- Type hints throughout with MyPy strict compliance
- Follows all infrastructure subsystem patterns from `INFRASTRUCTURE-SUBSYSTEMS.md`

### User Impact
- **Framework Developers**: Clean, documented API for implementing storage backends
- **Application Developers**: Will have a type-safe interface for storage operations
- **DevOps**: Can configure storage backends via environment variables without code changes
- **Future**: Enables easy addition of new storage backends (GCS, Azure Blob, etc.)

## Codebase Analysis

### Relevant Patterns

#### Infrastructure Subsystem Pattern
From `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` and `atoms/cache/`:
- Abstract base class (ABC) defining backend contract
- Factory pattern for singleton management
- Configuration-driven backend selection
- Swappable implementations via settings
- Async context manager support
- Health check capabilities

#### Reference Implementation: Cache Subsystem
`pattern_stack/atoms/cache/` provides the exact blueprint:
```
cache/
├── __init__.py          # Public API exports
├── base.py              # CacheBase ABC
├── backends/
│   ├── __init__.py
│   ├── memory.py
│   └── redis.py
├── factory.py           # get_cache() singleton
├── types.py             # Type definitions
├── decorators.py        # Optional convenience
└── metrics.py           # Optional metrics
```

Storage will follow this same structure but adapted for file operations.

### Similar Implementations

**Cache Base Class** (`atoms/cache/base.py`):
- Uses ABC with @abstractmethod
- Supports async context managers (`__aenter__`, `__aexit__`)
- Includes default `health_check()` implementation
- Optional metrics support
- Returns `Self` type for context manager

**Configuration Patterns** (`atoms/config/settings.py`, `atoms/config/database.py`):
- BaseSettings for environment variable support
- Field() with descriptions and defaults
- @field_validator for custom validation
- Literal types for enums
- model_config with env_file support

**Pydantic Schemas** (`atoms/api/pagination.py`, `atoms/config/database.py`):
- BaseModel for structured data
- Field() for validation rules
- @property for computed values
- Detailed descriptions for API docs

### Architectural Constraints

1. **Atoms-only imports**: Can only import from other atoms (preferably `atoms/shared/`)
2. **Type safety**: MyPy strict mode compliance required
3. **Async-first**: All I/O operations must be async
4. **No backend implementation**: This task only creates foundation, no actual S3/MinIO code
5. **Testing**: 80%+ coverage requirement (targeting 90% for this task)
6. **Documentation**: Clear docstrings following project conventions

## Implementation Plan

### Phase 1: Foundation Setup
Create directory structure and base configuration.

**Why**: Establish the subsystem structure before adding any code.

**Tasks**:
1. Create directory structure
   - Directory: `pattern_stack/atoms/storage/`
   - Action: Create all required directories and __init__.py files
   - Pattern: Mirror `atoms/cache/` structure

2. Add dependencies to pyproject.toml
   - File: `pyproject.toml`
   - Action: Add aioboto3 and type stubs
   - Reference: Lines 15-40 (dependencies section)

### Phase 2: Core Schemas & Types
Implement Pydantic schemas and type definitions.

**Why**: Schemas define the data structures before the operations that use them.

**Tasks**:
1. Create type definitions in `types.py`
   - File: `pattern_stack/atoms/storage/types.py`
   - Action: Define type aliases for UploadFile and FileContent
   - Pattern: Similar to `atoms/cache/types.py`

2. Create Pydantic schemas in `schemas.py`
   - File: `pattern_stack/atoms/storage/schemas.py`
   - Action: Implement UploadResult, FileMetadata, BucketConfig
   - Pattern: Follow `atoms/api/pagination.py` schema patterns

3. Create configuration in `config.py`
   - File: `pattern_stack/atoms/storage/config.py`
   - Action: Implement StorageSettings extending BaseSettings
   - Pattern: Follow `atoms/config/database.py` pattern

### Phase 3: Abstract Base Class
Implement the StorageBase ABC.

**Why**: Defines the contract that all storage backends must implement.

**Tasks**:
1. Create abstract base class
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Implement StorageBase with all abstract methods
   - Pattern: Mirror `atoms/cache/base.py` structure

2. Add context manager support
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Implement `__aenter__` and `__aexit__`
   - Pattern: Same as CacheBase

### Phase 4: Testing
Comprehensive unit tests for all components.

**Why**: TDD approach ensures correctness and enables future refactoring.

**Tasks**:
1. Test schemas
   - File: `pattern_stack/__tests__/atoms/storage/test_schemas.py`
   - Action: Test validation for all schema classes
   - Pattern: Follow `test_config/test_database.py` patterns

2. Test configuration
   - File: `pattern_stack/__tests__/atoms/storage/test_config.py`
   - Action: Test StorageSettings loading and validation
   - Pattern: Follow `test_config/test_database.py` patterns

3. Test base class structure
   - File: `pattern_stack/__tests__/atoms/storage/test_base.py`
   - Action: Test abstract methods are defined correctly
   - Pattern: Follow `test_cache/test_base_contract.py` patterns

## Detailed Task Breakdown

### Task 1: Create Directory Structure

**Files to Create**:
- `pattern_stack/atoms/storage/__init__.py`
- `pattern_stack/atoms/storage/backends/__init__.py`

**Implementation Guidance**:
```python
# pattern_stack/atoms/storage/__init__.py
"""Storage subsystem - provides object storage with swappable backends.

This is a foundational module that will be populated in future tasks.
For now, it defines the structure only.

Public API (to be implemented):
- StorageBase: abstract contract for storage backends
- get_storage(): obtain configured storage instance (future)
- Storage operations (future)
"""

__all__: list[str] = []
```

```python
# pattern_stack/atoms/storage/backends/__init__.py
"""Storage backend implementations.

Backends will be added in future tasks (S3, MinIO, local filesystem).
"""

__all__: list[str] = []
```

**Tests**: Directory structure verification in test setup.

---

### Task 2: Add Dependencies to pyproject.toml

**File**: `pyproject.toml`

**Action**: Add aioboto3 to dependencies and type stubs to dev dependencies

**Implementation Guidance**:

In the `[project]` dependencies section (around line 15-40), add:
```toml
dependencies = [
    # ... existing dependencies ...
    "aioboto3>=13.0.0",
]
```

In the `[dependency-groups]` dev section (around line 299-318), add:
```toml
dev = [
    # ... existing dev dependencies ...
    "types-aioboto3[s3]>=13.0.0",
]
```

**Reference**: Lines 15-40 for dependencies, lines 299-318 for dev dependencies

**Tests**: Dependencies can be imported in tests.

---

### Task 3: Create Type Definitions

**File**: `pattern_stack/atoms/storage/types.py`

**Action**: Define type aliases for storage operations

**Implementation Guidance**:
```python
"""Type definitions for storage subsystem.

Provides type annotations for storage operations.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

# Type alias for file-like objects that can be uploaded
# This could be bytes, file handle, or streaming content
UploadFile = bytes | str

# Type alias for downloaded file content
FileContent = bytes


@runtime_checkable
class FileProtocol(Protocol):
    """Protocol for file-like objects that can be read."""

    async def read(self) -> bytes:
        """Read the entire file content."""
        ...

    async def seek(self, offset: int) -> int:
        """Seek to a position in the file."""
        ...
```

**Pattern**: Based on `atoms/cache/types.py` but adapted for file operations

**Tests**: Type checking with MyPy, basic protocol tests

---

### Task 4: Create Pydantic Schemas

**File**: `pattern_stack/atoms/storage/schemas.py`

**Action**: Implement all three schema classes

**Implementation Guidance**:
```python
"""Pydantic schemas for storage subsystem.

Defines structured data models for storage operations.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class UploadResult(BaseModel):
    """Result of a successful file upload operation.

    Attributes:
        bucket: The bucket where the file was stored
        key: The object key (path) in the bucket
        url: Public or presigned URL to access the file
        size: Size of the uploaded file in bytes
        content_type: MIME type of the uploaded file
        metadata: Additional metadata attached to the upload
    """

    bucket: str = Field(description="Bucket name where file is stored")
    key: str = Field(description="Object key (path) in the bucket")
    url: str = Field(description="URL to access the uploaded file")
    size: int = Field(ge=0, description="File size in bytes")
    content_type: str = Field(description="MIME type of the file")
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )

    @field_validator("bucket", "key")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate that bucket and key are not empty."""
        if not v or not v.strip():
            raise ValueError("Value cannot be empty")
        return v.strip()

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        """Validate URL format."""
        if not v.startswith(("http://", "https://", "s3://")):
            raise ValueError("URL must start with http://, https://, or s3://")
        return v

    model_config = {"validate_assignment": True}


class FileMetadata(BaseModel):
    """Metadata for a stored file.

    Attributes:
        bucket: The bucket where the file is stored
        key: The object key (path) in the bucket
        size: Size of the file in bytes
        content_type: MIME type of the file
        last_modified: Timestamp when file was last modified
        etag: Entity tag (hash) of the file
    """

    bucket: str = Field(description="Bucket name")
    key: str = Field(description="Object key")
    size: int = Field(ge=0, description="File size in bytes")
    content_type: str = Field(description="MIME type")
    last_modified: datetime = Field(description="Last modification timestamp")
    etag: str | None = Field(default=None, description="Entity tag (hash)")

    @field_validator("bucket", "key")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate that bucket and key are not empty."""
        if not v or not v.strip():
            raise ValueError("Value cannot be empty")
        return v.strip()

    model_config = {"validate_assignment": True}


class BucketConfig(BaseModel):
    """Configuration for a storage bucket.

    Attributes:
        name: The bucket name
        category_prefixes: Mapping of categories to key prefixes
        region: AWS region for the bucket
        storage_class: Storage class (STANDARD, GLACIER, etc.)
    """

    name: str = Field(description="Bucket name")
    category_prefixes: dict[str, str] = Field(
        default_factory=dict, description="Category to prefix mapping"
    )
    region: str = Field(default="us-east-1", description="AWS region")
    storage_class: str = Field(
        default="STANDARD", description="Storage class (STANDARD, GLACIER, etc.)"
    )

    @field_validator("name")
    @classmethod
    def validate_bucket_name(cls, v: str) -> str:
        """Validate bucket name follows AWS S3 naming rules."""
        if not v:
            raise ValueError("Bucket name cannot be empty")
        if len(v) < 3 or len(v) > 63:
            raise ValueError("Bucket name must be between 3 and 63 characters")
        if not v[0].isalnum() or not v[-1].isalnum():
            raise ValueError("Bucket name must start and end with alphanumeric")
        return v.lower()

    @field_validator("storage_class")
    @classmethod
    def validate_storage_class(cls, v: str) -> str:
        """Validate storage class is a known value."""
        valid_classes = [
            "STANDARD",
            "REDUCED_REDUNDANCY",
            "STANDARD_IA",
            "ONEZONE_IA",
            "INTELLIGENT_TIERING",
            "GLACIER",
            "DEEP_ARCHIVE",
            "GLACIER_IR",
        ]
        if v.upper() not in valid_classes:
            raise ValueError(
                f"Storage class must be one of: {', '.join(valid_classes)}"
            )
        return v.upper()

    model_config = {"validate_assignment": True}
```

**Pattern**: Follow `atoms/api/pagination.py` and `atoms/config/database.py` schema patterns

**Tests**: Extensive validation testing in `test_schemas.py`

---

### Task 5: Create Configuration Class

**File**: `pattern_stack/atoms/storage/config.py`

**Action**: Implement StorageSettings extending BaseSettings

**Implementation Guidance**:
```python
"""Storage subsystem configuration.

Defines settings for storage backends loaded from environment variables.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings


class StorageSettings(BaseSettings):
    """Storage configuration with environment variable support.

    All settings can be overridden via environment variables with STORAGE_ prefix.
    """

    # Backend selection
    STORAGE_BACKEND: Literal["s3", "local"] = Field(
        default="s3", description="Storage backend type (s3, local)"
    )

    # S3/MinIO connection settings
    STORAGE_ENDPOINT: str | None = Field(
        default=None,
        description="S3-compatible endpoint URL (for MinIO, LocalStack, etc.)",
    )
    STORAGE_ACCESS_KEY: str = Field(
        default="", description="Storage access key (AWS_ACCESS_KEY_ID equivalent)"
    )
    STORAGE_SECRET_KEY: str = Field(
        default="", description="Storage secret key (AWS_SECRET_ACCESS_KEY equivalent)"
    )
    STORAGE_REGION: str = Field(
        default="us-east-1", description="Storage region (AWS region)"
    )
    STORAGE_USE_SSL: bool = Field(
        default=True, description="Use SSL/TLS for storage connections"
    )

    # Bucket mappings (category -> bucket name)
    STORAGE_BUCKET_MAPPINGS: dict[str, str] = Field(
        default_factory=lambda: {
            "attachments": "uploads",
            "templates": "sales-patterns",
            "exports": "sales-patterns",
            "system": "sales-patterns",
            "test": "test-data",
        },
        description="Mapping of logical categories to bucket names",
    )

    @field_validator("STORAGE_BACKEND")
    @classmethod
    def validate_backend(cls, v: str) -> str:
        """Validate storage backend is supported."""
        valid_backends = ["s3", "local"]
        if v not in valid_backends:
            raise ValueError(
                f"STORAGE_BACKEND must be one of: {', '.join(valid_backends)}"
            )
        return v

    @field_validator("STORAGE_REGION")
    @classmethod
    def validate_region(cls, v: str) -> str:
        """Validate region format."""
        if not v:
            raise ValueError("STORAGE_REGION cannot be empty")
        return v

    @field_validator("STORAGE_BUCKET_MAPPINGS")
    @classmethod
    def validate_bucket_mappings(cls, v: dict[str, str]) -> dict[str, str]:
        """Validate bucket mappings are not empty."""
        if not v:
            raise ValueError("STORAGE_BUCKET_MAPPINGS cannot be empty")
        for category, bucket in v.items():
            if not category or not bucket:
                raise ValueError(
                    f"Invalid mapping: category='{category}', bucket='{bucket}'"
                )
        return v

    def get_bucket_for_category(self, category: str) -> str:
        """Get the bucket name for a given category.

        Args:
            category: Logical category (e.g., 'attachments', 'templates')

        Returns:
            Bucket name for the category

        Raises:
            ValueError: If category is not mapped
        """
        if category not in self.STORAGE_BUCKET_MAPPINGS:
            raise ValueError(
                f"No bucket mapping for category '{category}'. "
                f"Available: {list(self.STORAGE_BUCKET_MAPPINGS.keys())}"
            )
        return self.STORAGE_BUCKET_MAPPINGS[category]

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "validate_assignment": True,
        "extra": "allow",
    }


@lru_cache
def get_storage_settings() -> StorageSettings:
    """Get cached storage settings instance."""
    return StorageSettings()
```

**Pattern**: Follow `atoms/config/settings.py` and `atoms/config/database.py` patterns

**Tests**: Configuration loading and validation in `test_config.py`

---

### Task 6: Create Abstract Base Class

**File**: `pattern_stack/atoms/storage/base.py`

**Action**: Implement StorageBase ABC with all abstract methods

**Implementation Guidance**:
```python
"""Abstract base contract for storage backends.

Defines the minimal async API that all storage backends must implement.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Self

if TYPE_CHECKING:
    from types import TracebackType

    from pattern_stack.atoms.storage.schemas import FileMetadata, UploadResult


class StorageBase(ABC):
    """Abstract base class for storage backend implementations.

    All storage backends must implement these methods to provide
    object storage functionality.
    """

    @abstractmethod
    async def upload(
        self,
        file: bytes,
        category: str,
        filename: str,
        metadata: dict[str, Any] | None = None,
    ) -> UploadResult:
        """Upload a file to storage.

        Args:
            file: File content as bytes
            category: Logical category (maps to bucket via config)
            filename: Desired filename (will be used as key)
            metadata: Optional metadata to attach to the file

        Returns:
            UploadResult with bucket, key, url, size, content_type, metadata

        Raises:
            StorageError: If upload fails
        """
        raise NotImplementedError

    @abstractmethod
    async def download(self, bucket: str, key: str) -> bytes:
        """Download a file from storage.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket

        Returns:
            File content as bytes

        Raises:
            StorageError: If download fails or file not found
        """
        raise NotImplementedError

    @abstractmethod
    async def delete(self, bucket: str, key: str) -> bool:
        """Delete a file from storage.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket

        Returns:
            True if file was deleted, False if file didn't exist

        Raises:
            StorageError: If delete operation fails
        """
        raise NotImplementedError

    @abstractmethod
    async def get_presigned_url(
        self, bucket: str, key: str, expires_in: int = 3600
    ) -> str:
        """Generate a presigned URL for temporary access to a file.

        Args:
            bucket: Bucket name
            key: Object key (path) in the bucket
            expires_in: URL expiration time in seconds (default: 1 hour)

        Returns:
            Presigned URL as string

        Raises:
            StorageError: If URL generation fails
        """
        raise NotImplementedError

    @abstractmethod
    async def list_files(
        self, bucket: str, prefix: str = ""
    ) -> list[FileMetadata]:
        """List files in a bucket with optional prefix filter.

        Args:
            bucket: Bucket name
            prefix: Optional key prefix to filter results

        Returns:
            List of FileMetadata objects

        Raises:
            StorageError: If listing fails
        """
        raise NotImplementedError

    async def health_check(self) -> bool:
        """Check if storage backend is healthy and accessible.

        Returns:
            True if storage is operational, False otherwise.

        Note:
            Default implementation returns True. Backends should override
            to perform actual health checks (e.g., list buckets, ping endpoint).
        """
        return True

    async def __aenter__(self) -> Self:
        """Enter async context manager.

        Returns:
            Self for use in async with statements.
        """
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit async context manager.

        Default implementation does nothing. Subclasses can override
        to perform cleanup (e.g., close connections, cleanup temporary files).
        """
        pass
```

**Pattern**: Mirror `atoms/cache/base.py` structure exactly

**Tests**: Abstract method verification in `test_base.py`

---

### Task 7: Test Schemas

**File**: `pattern_stack/__tests__/atoms/storage/test_schemas.py`

**Action**: Comprehensive validation testing for all schemas

**Implementation Guidance**:
```python
"""Tests for storage subsystem schemas."""

import pytest
from datetime import datetime, UTC
from pydantic import ValidationError

from pattern_stack.atoms.storage.schemas import (
    UploadResult,
    FileMetadata,
    BucketConfig,
)


class TestUploadResult:
    """Test UploadResult schema."""

    def test_valid_upload_result(self):
        """Test creating valid UploadResult."""
        result = UploadResult(
            bucket="test-bucket",
            key="path/to/file.txt",
            url="https://example.com/file.txt",
            size=1024,
            content_type="text/plain",
            metadata={"user_id": "123"},
        )

        assert result.bucket == "test-bucket"
        assert result.key == "path/to/file.txt"
        assert result.url == "https://example.com/file.txt"
        assert result.size == 1024
        assert result.content_type == "text/plain"
        assert result.metadata == {"user_id": "123"}

    def test_upload_result_with_defaults(self):
        """Test UploadResult with default metadata."""
        result = UploadResult(
            bucket="bucket",
            key="key",
            url="https://example.com/file",
            size=100,
            content_type="application/octet-stream",
        )

        assert result.metadata == {}

    def test_upload_result_empty_bucket(self):
        """Test that empty bucket raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            UploadResult(
                bucket="",
                key="key",
                url="https://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_empty_key(self):
        """Test that empty key raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            UploadResult(
                bucket="bucket",
                key="   ",
                url="https://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_negative_size(self):
        """Test that negative size raises validation error."""
        with pytest.raises(ValidationError):
            UploadResult(
                bucket="bucket",
                key="key",
                url="https://example.com/file",
                size=-1,
                content_type="text/plain",
            )

    def test_upload_result_invalid_url(self):
        """Test that invalid URL raises validation error."""
        with pytest.raises(
            ValidationError, match="URL must start with http://, https://, or s3://"
        ):
            UploadResult(
                bucket="bucket",
                key="key",
                url="ftp://example.com/file",
                size=100,
                content_type="text/plain",
            )

    def test_upload_result_s3_url(self):
        """Test that s3:// URLs are valid."""
        result = UploadResult(
            bucket="bucket",
            key="key",
            url="s3://bucket/key",
            size=100,
            content_type="text/plain",
        )
        assert result.url == "s3://bucket/key"


class TestFileMetadata:
    """Test FileMetadata schema."""

    def test_valid_file_metadata(self):
        """Test creating valid FileMetadata."""
        now = datetime.now(UTC)
        metadata = FileMetadata(
            bucket="test-bucket",
            key="file.txt",
            size=2048,
            content_type="text/plain",
            last_modified=now,
            etag="abc123",
        )

        assert metadata.bucket == "test-bucket"
        assert metadata.key == "file.txt"
        assert metadata.size == 2048
        assert metadata.content_type == "text/plain"
        assert metadata.last_modified == now
        assert metadata.etag == "abc123"

    def test_file_metadata_without_etag(self):
        """Test FileMetadata with no etag."""
        metadata = FileMetadata(
            bucket="bucket",
            key="key",
            size=100,
            content_type="text/plain",
            last_modified=datetime.now(UTC),
        )

        assert metadata.etag is None

    def test_file_metadata_empty_bucket(self):
        """Test that empty bucket raises validation error."""
        with pytest.raises(ValidationError, match="Value cannot be empty"):
            FileMetadata(
                bucket="",
                key="key",
                size=100,
                content_type="text/plain",
                last_modified=datetime.now(UTC),
            )


class TestBucketConfig:
    """Test BucketConfig schema."""

    def test_valid_bucket_config(self):
        """Test creating valid BucketConfig."""
        config = BucketConfig(
            name="my-bucket",
            category_prefixes={"attachments": "uploads/", "templates": "templates/"},
            region="us-west-2",
            storage_class="STANDARD_IA",
        )

        assert config.name == "my-bucket"
        assert config.category_prefixes == {
            "attachments": "uploads/",
            "templates": "templates/",
        }
        assert config.region == "us-west-2"
        assert config.storage_class == "STANDARD_IA"

    def test_bucket_config_defaults(self):
        """Test BucketConfig with default values."""
        config = BucketConfig(name="test-bucket")

        assert config.category_prefixes == {}
        assert config.region == "us-east-1"
        assert config.storage_class == "STANDARD"

    def test_bucket_config_name_validation_length(self):
        """Test bucket name length validation."""
        # Too short
        with pytest.raises(
            ValidationError, match="Bucket name must be between 3 and 63 characters"
        ):
            BucketConfig(name="ab")

        # Too long
        with pytest.raises(
            ValidationError, match="Bucket name must be between 3 and 63 characters"
        ):
            BucketConfig(name="a" * 64)

    def test_bucket_config_name_validation_format(self):
        """Test bucket name format validation."""
        # Must start with alphanumeric
        with pytest.raises(
            ValidationError, match="Bucket name must start and end with alphanumeric"
        ):
            BucketConfig(name="-bucket")

        # Must end with alphanumeric
        with pytest.raises(
            ValidationError, match="Bucket name must start and end with alphanumeric"
        ):
            BucketConfig(name="bucket-")

    def test_bucket_config_name_lowercase(self):
        """Test that bucket name is converted to lowercase."""
        config = BucketConfig(name="MyBucket")
        assert config.name == "mybucket"

    def test_bucket_config_invalid_storage_class(self):
        """Test invalid storage class raises validation error."""
        with pytest.raises(ValidationError, match="Storage class must be one of"):
            BucketConfig(name="bucket", storage_class="INVALID")

    def test_bucket_config_storage_class_case_insensitive(self):
        """Test storage class is case-insensitive."""
        config = BucketConfig(name="bucket", storage_class="glacier")
        assert config.storage_class == "GLACIER"
```

**Pattern**: Follow `test_config/test_database.py` testing patterns

**Tests**: This IS the test file - runs via pytest

---

### Task 8: Test Configuration

**File**: `pattern_stack/__tests__/atoms/storage/test_config.py`

**Action**: Test StorageSettings loading and validation

**Implementation Guidance**:
```python
"""Tests for storage configuration."""

import pytest
from pydantic import ValidationError

from pattern_stack.atoms.storage.config import StorageSettings, get_storage_settings


class TestStorageSettings:
    """Test StorageSettings configuration."""

    def test_default_values(self):
        """Test default configuration values."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="test-key", STORAGE_SECRET_KEY="test-secret"
        )

        assert settings.STORAGE_BACKEND == "s3"
        assert settings.STORAGE_ENDPOINT is None
        assert settings.STORAGE_REGION == "us-east-1"
        assert settings.STORAGE_USE_SSL is True
        assert settings.STORAGE_BUCKET_MAPPINGS == {
            "attachments": "uploads",
            "templates": "sales-patterns",
            "exports": "sales-patterns",
            "system": "sales-patterns",
            "test": "test-data",
        }

    def test_custom_values(self):
        """Test custom configuration values."""
        settings = StorageSettings(
            STORAGE_BACKEND="local",
            STORAGE_ENDPOINT="http://localhost:9000",
            STORAGE_ACCESS_KEY="minioadmin",
            STORAGE_SECRET_KEY="minioadmin",
            STORAGE_REGION="us-west-2",
            STORAGE_USE_SSL=False,
            STORAGE_BUCKET_MAPPINGS={"uploads": "my-uploads"},
        )

        assert settings.STORAGE_BACKEND == "local"
        assert settings.STORAGE_ENDPOINT == "http://localhost:9000"
        assert settings.STORAGE_ACCESS_KEY == "minioadmin"
        assert settings.STORAGE_SECRET_KEY == "minioadmin"
        assert settings.STORAGE_REGION == "us-west-2"
        assert settings.STORAGE_USE_SSL is False
        assert settings.STORAGE_BUCKET_MAPPINGS == {"uploads": "my-uploads"}

    def test_invalid_backend(self):
        """Test invalid backend raises validation error."""
        with pytest.raises(
            ValidationError, match="STORAGE_BACKEND must be one of: s3, local"
        ):
            StorageSettings(
                STORAGE_BACKEND="gcs",
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
            )

    def test_empty_region(self):
        """Test empty region raises validation error."""
        with pytest.raises(ValidationError, match="STORAGE_REGION cannot be empty"):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_REGION="",
            )

    def test_empty_bucket_mappings(self):
        """Test empty bucket mappings raises validation error."""
        with pytest.raises(
            ValidationError, match="STORAGE_BUCKET_MAPPINGS cannot be empty"
        ):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_BUCKET_MAPPINGS={},
            )

    def test_invalid_bucket_mapping(self):
        """Test invalid bucket mapping raises validation error."""
        with pytest.raises(ValidationError, match="Invalid mapping"):
            StorageSettings(
                STORAGE_ACCESS_KEY="key",
                STORAGE_SECRET_KEY="secret",
                STORAGE_BUCKET_MAPPINGS={"": "bucket"},
            )

    def test_get_bucket_for_category(self):
        """Test getting bucket for a category."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="key", STORAGE_SECRET_KEY="secret"
        )

        assert settings.get_bucket_for_category("attachments") == "uploads"
        assert settings.get_bucket_for_category("templates") == "sales-patterns"

    def test_get_bucket_for_invalid_category(self):
        """Test getting bucket for invalid category raises error."""
        settings = StorageSettings(
            STORAGE_ACCESS_KEY="key", STORAGE_SECRET_KEY="secret"
        )

        with pytest.raises(ValueError, match="No bucket mapping for category"):
            settings.get_bucket_for_category("invalid")

    def test_get_storage_settings_cached(self):
        """Test that get_storage_settings returns cached instance."""
        # Note: This test may interfere with other tests due to lru_cache
        # In production, you'd want to clear the cache or use a test-specific getter
        settings1 = get_storage_settings()
        settings2 = get_storage_settings()

        assert settings1 is settings2


class TestStorageSettingsEnvironment:
    """Test StorageSettings with environment variables."""

    def test_loads_from_env(self, monkeypatch):
        """Test loading settings from environment variables."""
        monkeypatch.setenv("STORAGE_BACKEND", "local")
        monkeypatch.setenv("STORAGE_ENDPOINT", "http://localhost:9000")
        monkeypatch.setenv("STORAGE_ACCESS_KEY", "test-key")
        monkeypatch.setenv("STORAGE_SECRET_KEY", "test-secret")
        monkeypatch.setenv("STORAGE_REGION", "eu-west-1")

        # Clear lru_cache
        get_storage_settings.cache_clear()

        settings = StorageSettings()

        assert settings.STORAGE_BACKEND == "local"
        assert settings.STORAGE_ENDPOINT == "http://localhost:9000"
        assert settings.STORAGE_ACCESS_KEY == "test-key"
        assert settings.STORAGE_SECRET_KEY == "test-secret"
        assert settings.STORAGE_REGION == "eu-west-1"
```

**Pattern**: Follow `test_config/test_database.py` testing patterns

**Tests**: This IS the test file - runs via pytest

---

### Task 9: Test Base Class

**File**: `pattern_stack/__tests__/atoms/storage/test_base.py`

**Action**: Test that abstract base class is correctly defined

**Implementation Guidance**:
```python
"""Tests for storage base class."""

import pytest
from abc import ABC

from pattern_stack.atoms.storage.base import StorageBase


class TestStorageBase:
    """Test StorageBase abstract class."""

    def test_is_abstract(self):
        """Test that StorageBase is an abstract class."""
        assert issubclass(StorageBase, ABC)

    def test_cannot_instantiate(self):
        """Test that StorageBase cannot be instantiated directly."""
        with pytest.raises(TypeError, match="Can't instantiate abstract class"):
            StorageBase()

    def test_has_required_methods(self):
        """Test that StorageBase defines all required abstract methods."""
        required_methods = [
            "upload",
            "download",
            "delete",
            "get_presigned_url",
            "list_files",
        ]

        for method_name in required_methods:
            assert hasattr(StorageBase, method_name)
            method = getattr(StorageBase, method_name)
            assert callable(method)

    def test_has_health_check(self):
        """Test that StorageBase has health_check method."""
        assert hasattr(StorageBase, "health_check")
        assert callable(StorageBase.health_check)

    def test_has_context_manager_methods(self):
        """Test that StorageBase has async context manager methods."""
        assert hasattr(StorageBase, "__aenter__")
        assert hasattr(StorageBase, "__aexit__")


class TestStorageBaseImplementation:
    """Test implementing StorageBase."""

    @pytest.mark.asyncio
    async def test_can_implement_storage_base(self):
        """Test that a concrete class can implement StorageBase."""

        class TestStorage(StorageBase):
            async def upload(self, file, category, filename, metadata=None):
                return {"bucket": "test", "key": "test"}

            async def download(self, bucket, key):
                return b"test"

            async def delete(self, bucket, key):
                return True

            async def get_presigned_url(self, bucket, key, expires_in=3600):
                return "https://example.com/test"

            async def list_files(self, bucket, prefix=""):
                return []

        # Should be able to instantiate
        storage = TestStorage()
        assert isinstance(storage, StorageBase)

        # Should work as context manager
        async with storage as s:
            assert s is storage

    @pytest.mark.asyncio
    async def test_health_check_default(self):
        """Test that default health_check returns True."""

        class TestStorage(StorageBase):
            async def upload(self, file, category, filename, metadata=None):
                return {"bucket": "test", "key": "test"}

            async def download(self, bucket, key):
                return b"test"

            async def delete(self, bucket, key):
                return True

            async def get_presigned_url(self, bucket, key, expires_in=3600):
                return "https://example.com/test"

            async def list_files(self, bucket, prefix=""):
                return []

        storage = TestStorage()
        assert await storage.health_check() is True
```

**Pattern**: Follow `test_cache/test_base_contract.py` testing patterns

**Tests**: This IS the test file - runs via pytest

---

### Task 10: Create Test __init__.py

**File**: `pattern_stack/__tests__/atoms/storage/__init__.py`

**Action**: Create empty init file for test package

**Implementation Guidance**:
```python
"""Tests for storage subsystem."""
```

**Tests**: Package structure verification

---

### Task 11: Update Main Storage __init__.py

**File**: `pattern_stack/atoms/storage/__init__.py`

**Action**: Export public API (schemas and base class only, no factory yet)

**Implementation Guidance**:
```python
"""Storage subsystem - provides object storage with swappable backends.

This is the foundation of the storage subsystem. Backend implementations
and factory functions will be added in future tasks.

Public API:
- StorageBase: abstract contract for storage backends
- UploadResult: schema for upload operation results
- FileMetadata: schema for file metadata
- BucketConfig: schema for bucket configuration
- StorageSettings: configuration class
- get_storage_settings: get cached settings instance
"""

from pattern_stack.atoms.storage.base import StorageBase
from pattern_stack.atoms.storage.config import StorageSettings, get_storage_settings
from pattern_stack.atoms.storage.schemas import (
    BucketConfig,
    FileMetadata,
    UploadResult,
)

__all__ = [
    "StorageBase",
    "UploadResult",
    "FileMetadata",
    "BucketConfig",
    "StorageSettings",
    "get_storage_settings",
]
```

**Tests**: Import tests to verify public API

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Public API for the storage subsystem

**Lines**: ~30 lines

**Complexity**: Low - Just imports and exports

---

#### `pattern_stack/atoms/storage/base.py`
**Why**: Abstract base class defining storage contract

**Lines**: ~120 lines

**Complexity**: Medium - ABC with type hints and docstrings

---

#### `pattern_stack/atoms/storage/schemas.py`
**Why**: Pydantic schemas for structured data

**Lines**: ~150 lines

**Complexity**: Medium - Three schema classes with validation

---

#### `pattern_stack/atoms/storage/config.py`
**Why**: Configuration class for storage settings

**Lines**: ~100 lines

**Complexity**: Medium - BaseSettings with validators

---

#### `pattern_stack/atoms/storage/types.py`
**Why**: Type definitions for type safety

**Lines**: ~30 lines

**Complexity**: Low - Type aliases and protocols

---

#### `pattern_stack/atoms/storage/backends/__init__.py`
**Why**: Placeholder for future backend implementations

**Lines**: ~5 lines

**Complexity**: Low - Empty placeholder

---

#### `pattern_stack/__tests__/atoms/storage/__init__.py`
**Why**: Test package initialization

**Lines**: ~5 lines

**Complexity**: Low - Empty docstring

---

#### `pattern_stack/__tests__/atoms/storage/test_schemas.py`
**Why**: Comprehensive schema validation tests

**Lines**: ~200 lines

**Complexity**: High - Many test cases covering validation

---

#### `pattern_stack/__tests__/atoms/storage/test_config.py`
**Why**: Configuration loading and validation tests

**Lines**: ~120 lines

**Complexity**: Medium - Config and environment tests

---

#### `pattern_stack/__tests__/atoms/storage/test_base.py`
**Why**: Base class structure tests

**Lines**: ~100 lines

**Complexity**: Medium - Abstract class verification

### Files to Modify

#### `pyproject.toml`
**Why**: Add aioboto3 dependencies

**Changes**:
- Add `aioboto3>=13.0.0` to dependencies
- Add `types-aioboto3[s3]>=13.0.0` to dev dependencies

**Lines affected**: ~2 lines added

**Complexity**: Low - Simple dependency addition

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_schemas.py`

**Test Cases**:

1. **TestUploadResult**
   - Setup: Create UploadResult with valid data
   - Action: Validate all fields
   - Assert: All fields correctly set

2. **test_upload_result_empty_bucket**
   - Setup: Attempt to create UploadResult with empty bucket
   - Action: Validation runs
   - Assert: ValidationError raised with "Value cannot be empty"

3. **test_upload_result_negative_size**
   - Setup: Attempt to create UploadResult with negative size
   - Action: Validation runs
   - Assert: ValidationError raised

4. **test_upload_result_invalid_url**
   - Setup: Attempt to create UploadResult with invalid URL
   - Action: Validation runs
   - Assert: ValidationError raised with URL format message

5. **TestFileMetadata**
   - Setup: Create FileMetadata with valid data
   - Action: Validate all fields including optional etag
   - Assert: Fields correctly set, None handled

6. **TestBucketConfig**
   - Setup: Create BucketConfig with valid data
   - Action: Validate name, region, storage class
   - Assert: Validation rules applied (lowercase, length, format)

---

**File**: `pattern_stack/__tests__/atoms/storage/test_config.py`

**Test Cases**:

1. **test_default_values**
   - Setup: Create StorageSettings without overrides
   - Action: Access all fields
   - Assert: Defaults match specification

2. **test_custom_values**
   - Setup: Create StorageSettings with all custom values
   - Action: Validate custom values accepted
   - Assert: All custom values correctly set

3. **test_invalid_backend**
   - Setup: Attempt to set invalid backend
   - Action: Validation runs
   - Assert: ValidationError raised

4. **test_get_bucket_for_category**
   - Setup: Create settings with default mappings
   - Action: Call get_bucket_for_category()
   - Assert: Correct bucket returned for each category

5. **test_get_bucket_for_invalid_category**
   - Setup: Create settings with default mappings
   - Action: Call get_bucket_for_category("invalid")
   - Assert: ValueError raised with helpful message

6. **test_loads_from_env**
   - Setup: Set environment variables
   - Action: Create StorageSettings
   - Assert: Values loaded from environment

---

**File**: `pattern_stack/__tests__/atoms/storage/test_base.py`

**Test Cases**:

1. **test_is_abstract**
   - Setup: Import StorageBase
   - Action: Check if ABC subclass
   - Assert: issubclass(StorageBase, ABC) is True

2. **test_cannot_instantiate**
   - Setup: Attempt to create StorageBase()
   - Action: Instantiation attempted
   - Assert: TypeError raised

3. **test_has_required_methods**
   - Setup: Get StorageBase class
   - Action: Check for all abstract methods
   - Assert: upload, download, delete, get_presigned_url, list_files exist

4. **test_can_implement_storage_base**
   - Setup: Create concrete implementation
   - Action: Implement all abstract methods
   - Assert: Can instantiate and use

5. **test_health_check_default**
   - Setup: Create minimal concrete implementation
   - Action: Call health_check()
   - Assert: Returns True by default

### Edge Cases

1. **Whitespace-only strings**
   - Scenario: Bucket or key is "   "
   - Expected: ValidationError with "Value cannot be empty"
   - Test: In test_schemas.py

2. **Bucket name edge cases**
   - Scenario: Names at boundary (3 chars, 63 chars)
   - Expected: Valid at boundaries, invalid beyond
   - Test: In test_schemas.py

3. **Empty bucket mappings**
   - Scenario: STORAGE_BUCKET_MAPPINGS = {}
   - Expected: ValidationError
   - Test: In test_config.py

4. **Missing category in mappings**
   - Scenario: Request bucket for unmapped category
   - Expected: ValueError with available categories listed
   - Test: In test_config.py

## Dependencies

### Existing Dependencies Used
- `pydantic>=2.0.0` - Schema validation and configuration
- `pydantic-settings>=2.0.0` - Environment-based settings

### New Dependencies Needed

**aioboto3** (production dependency):
- **Why needed**: Async AWS S3/MinIO client for future backend implementations
- **Version**: `>=13.0.0`
- **Installation**: Added to `[project.dependencies]`
- **Usage**: Future S3 backend will use this for async operations

**types-aioboto3[s3]** (dev dependency):
- **Why needed**: Type stubs for aioboto3 to satisfy MyPy strict mode
- **Version**: `>=13.0.0`
- **Installation**: Added to `[dependency-groups.dev]`
- **Usage**: Type checking during development

## Validation Commands

Execute these commands to validate implementation:

```bash
# Install dependencies
uv sync --extra dev --extra test

# Run all tests for storage subsystem
pytest pattern_stack/__tests__/atoms/storage/ -v

# Run with coverage check (targeting 90%+)
pytest pattern_stack/__tests__/atoms/storage/ -v --cov=pattern_stack.atoms.storage --cov-report=term-missing --cov-fail-under=90

# Type checking
mypy pattern_stack/atoms/storage/

# Linting
ruff check pattern_stack/atoms/storage/
ruff format pattern_stack/atoms/storage/

# Full CI pipeline
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **No Backend Implementation in This Task**
   - This task only creates the foundation (ABC, schemas, config)
   - DO NOT implement actual S3 or MinIO backends
   - Factory pattern will be added in a future task

2. **Type Checking with TYPE_CHECKING**
   - Use `from __future__ import annotations` at top of every module
   - Import schemas in TYPE_CHECKING blocks to avoid circular imports
   - Return types use string literals when needed

3. **Abstract Methods Must Raise NotImplementedError**
   - All abstract methods should have `raise NotImplementedError` in body
   - This helps with documentation and error messages
   - Even though @abstractmethod prevents instantiation

4. **BaseSettings vs BaseModel**
   - StorageSettings extends `BaseSettings` (for env vars)
   - Schemas (UploadResult, etc.) extend `BaseModel` (for validation)
   - Don't confuse these two base classes

5. **Test Isolation**
   - `get_storage_settings()` uses `@lru_cache`
   - Clear cache in tests with `get_storage_settings.cache_clear()`
   - Use `monkeypatch` fixture for environment variables

### Performance Considerations

- `@lru_cache` on get_storage_settings() reduces config overhead
- Pydantic validation happens once at initialization
- No I/O operations in this foundation task (all async methods will be in backends)

### Security Considerations

- Access keys and secrets should come from environment variables
- Never commit credentials to version control
- Configuration validates bucket names to prevent injection
- URL validation prevents malicious URLs

### Future Enhancements

After this foundation is complete, future tasks will add:
1. S3 backend implementation (`backends/s3.py`)
2. MinIO backend implementation (uses S3 backend with custom endpoint)
3. Local filesystem backend (`backends/local.py`)
4. Factory pattern (`factory.py`) for backend selection
5. Public API convenience functions in `__init__.py`

## References

### Code References
- `pattern_stack/atoms/cache/base.py` - ABC pattern reference
- `pattern_stack/atoms/cache/factory.py` - Factory pattern (for future)
- `pattern_stack/atoms/cache/__init__.py` - Public API pattern
- `pattern_stack/atoms/config/settings.py` - BaseSettings pattern
- `pattern_stack/atoms/config/database.py` - Configuration validation
- `pattern_stack/atoms/api/pagination.py` - Pydantic schema pattern
- `pattern_stack/atoms/shared/events/types.py` - Type definitions pattern

### Documentation
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Complete subsystem guide
- `CLAUDE.md` - Project architecture and conventions
- `pyproject.toml` - Testing and linting configuration

## Estimated Effort

**Size**: Medium

**Breakdown**:
- Directory setup: 10 minutes
- Schemas implementation: 1 hour
- Configuration implementation: 45 minutes
- Base class implementation: 45 minutes
- Test writing: 2 hours
- Documentation and validation: 30 minutes

**Total**: ~5 hours

**Complexity Factors**:
- **Lower**: Clear patterns to follow from cache subsystem
- **Lower**: No actual backend implementation needed
- **Higher**: Comprehensive testing requirements (90%+ coverage)
- **Higher**: Strict type checking and validation rules

## Ready for Implementation

This spec is complete and ready for `/implement` workflow.

**Next Steps**:
1. Review this spec for completeness
2. Run `/implement BE-155` to begin TDD implementation
3. After implementation, verify with `/test` workflow
4. Create PR with `/pr` workflow

**Related Issues**:
- Parent: BE-154 (Storage Infrastructure Subsystem - Phase 1)
- Future: Backend implementations (S3, MinIO, local)
- Future: Factory pattern and public API
