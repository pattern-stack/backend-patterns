# Feature: Factory Pattern & Bucket Routing

## Metadata
- **Issue**: `BE-158`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T02:22:45Z
- **Session**: `2025-11-15_generate-spec_be-158_cc0270`

## Issue Context

### Problem Statement
The storage infrastructure subsystem (BE-154) needs a factory pattern to create storage backend instances and a bucket routing system to map storage categories (like "attachments", "templates", "exports") to their appropriate S3 buckets. Without this, applications cannot easily:
- Obtain storage instances without knowing implementation details
- Route files to correct buckets based on their category
- Generate consistent, valid S3 keys with proper prefixes
- Test storage functionality with singleton resets

### Solution Approach
Implement two core modules following Pattern Stack's infrastructure subsystem pattern:

1. **Factory Module** (`factory.py`): Provides singleton storage instance with settings-driven backend selection, mirroring the proven cache subsystem factory pattern
2. **Routing Module** (`routing.py`): Provides category-based bucket resolution and S3 key generation with UUID support and filename sanitization

Both modules follow the established patterns from `atoms/cache/` and guidelines in `atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`.

### Success Criteria
- `get_storage()` returns singleton StorageBase instance
- Backend selection based on `STORAGE_BACKEND` setting (currently only "s3")
- `resolve_bucket(category)` correctly maps categories to bucket names
- `generate_key(category, filename, unique=True)` creates valid S3 keys
- Filename sanitization handles unsafe characters
- `reset_storage()` enables test isolation
- 95%+ test coverage with comprehensive unit tests
- Type hints validated by MyPy strict mode

## Codebase Analysis

### Relevant Patterns

**Infrastructure Subsystem Factory Pattern** (`atoms/cache/factory.py`):
- Global singleton with lazy initialization
- Settings-driven backend selection via `getattr(settings, "BACKEND_NAME", "default")`
- Logging at initialization and completion
- TYPE_CHECKING imports to avoid circular dependencies
- Reset function for testing

**Abstract Base Class Pattern** (`atoms/cache/base.py`):
- ABC with abstractmethod decorators
- Clear docstrings for contract
- Async context manager support

**Pydantic Settings Pattern** (`atoms/config/settings.py`):
- Field() with defaults and descriptions
- Literal types for enums
- Environment variable mapping

### Similar Implementations

**Cache Factory** (`pattern_stack/atoms/cache/factory.py`):
```python
_cache_instance: CacheBase | None = None

def get_cache() -> CacheBase:
    global _cache_instance
    if _cache_instance is None:
        settings = get_settings()
        backend = getattr(settings, "CACHE_BACKEND", "memory")
        # ... initialize backend ...
        logger.info("Cache backend initialized")
    return _cache_instance

def reset_cache() -> None:
    global _cache_instance
    _cache_instance = None
```

**Events Factory** (`pattern_stack/atoms/shared/events/factory.py`):
- Similar pattern with auto-detection logic
- Deferred imports for backend implementations

### Architectural Constraints

**Infrastructure Subsystem Requirements**:
1. Return abstract base class (StorageBase), not concrete type
2. Use global singleton variable
3. Lazy initialization on first access
4. Settings-driven configuration
5. Logging with clear messages
6. TYPE_CHECKING pattern for imports
7. Reset function for test isolation

**Import Rules** (Atomic Architecture):
- Can only import from other atoms
- Prefer `atoms/shared/` when possible
- Use `from __future__ import annotations`
- Use TYPE_CHECKING for type-only imports

**Type Safety**:
- Full type hints (MyPy strict mode)
- Use `| None` instead of `Optional`
- Explicit return types

## Implementation Plan

### Phase 1: Factory Module Foundation

**Why**: The factory provides the entry point for all storage operations. It must be implemented first to enable dependency injection throughout the system.

**Tasks**:
1. Create factory module structure
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Create new file with imports and module docstring
   - Pattern: Follow `atoms/cache/factory.py` structure

2. Implement singleton storage instance
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Add global `_storage_instance` variable
   - Pattern: `_cache_instance: CacheBase | None = None`

3. Implement `get_storage()` function
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Create singleton factory with backend selection
   - Reference: `atoms/cache/factory.py:23-58`

4. Implement `reset_storage()` function
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Create reset function for testing
   - Reference: `atoms/cache/factory.py:61-64`

### Phase 2: Bucket Routing Implementation

**Why**: Applications need to route files to appropriate buckets based on category (attachments→uploads, templates→sales-patterns). This is domain logic specific to storage subsystem.

**Tasks**:
1. Create routing module structure
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Create new file with imports and module docstring
   - Pattern: New module, no direct equivalent in cache

2. Implement `BucketRouter` class
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Create class to encapsulate bucket routing logic
   - Pattern: Stateless utility class pattern

3. Implement `resolve_bucket()` function
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Map category to bucket using settings
   - Pattern: Dict lookup with error handling

4. Implement filename sanitization
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Create helper to sanitize filenames for S3
   - Pattern: Regex-based character replacement

5. Implement `generate_key()` function
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Generate S3 keys with category prefix and UUID
   - Pattern: String formatting with conditional UUID

### Phase 3: Integration & Error Handling

**Why**: Robust error handling and proper integration ensure the subsystem fails gracefully and provides clear feedback.

**Tasks**:
1. Add error handling to factory
   - File: `pattern_stack/atoms/storage/factory.py`
   - Action: Raise clear errors for unknown backends
   - Pattern: RuntimeError with descriptive messages

2. Add error handling to routing
   - File: `pattern_stack/atoms/storage/routing.py`
   - Action: Raise ValueError for unknown categories
   - Pattern: ValueError with category name in message

3. Add logging throughout
   - File: Both `factory.py` and `routing.py`
   - Action: Log initialization, operations, errors
   - Pattern: Use `get_logger(__name__)`

4. Validate integration with existing modules
   - Files: Check imports from `base.py`, `config.py`
   - Action: Ensure no circular dependencies
   - Pattern: TYPE_CHECKING imports

### Phase 4: Comprehensive Testing

**Why**: Following TDD principles ensures correctness and enables future refactoring. Pattern Stack requires 95%+ coverage for infrastructure subsystems.

**Tasks**:
1. Create test module for factory
   - File: `pattern_stack/__tests__/atoms/storage/test_factory.py`
   - Action: Create test file with fixtures
   - Pattern: Follow `__tests__/atoms/cache/test_factory.py`

2. Write factory unit tests
   - File: `pattern_stack/__tests__/atoms/storage/test_factory.py`
   - Action: Test singleton, reset, backend selection
   - Reference: Cache factory tests

3. Create test module for routing
   - File: `pattern_stack/__tests__/atoms/storage/test_routing.py`
   - Action: Create test file for routing logic
   - Pattern: Parametrized tests for multiple categories

4. Write routing unit tests
   - File: `pattern_stack/__tests__/atoms/storage/test_routing.py`
   - Action: Test bucket resolution, key generation, sanitization
   - Pattern: Edge cases for special characters

## Detailed Task Breakdown

### Task 1: Create Factory Module

**File**: `pattern_stack/atoms/storage/factory.py`

**Action**: Create factory module with singleton pattern for storage backend selection

**Implementation Guidance**:
```python
"""Factory for selecting and configuring the storage backend.

Follows the infrastructure subsystem pattern:
- Lazy, settings-driven backend selection
- Singleton instance with reset() helper for tests
- Mirrors pattern_stack.atoms.cache.factory
"""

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
        StorageBase: Configured storage backend instance

    Raises:
        RuntimeError: If requested backend is not implemented
    """
    global _storage_instance

    if _storage_instance is None:
        settings = get_settings()
        backend = getattr(settings, "STORAGE_BACKEND", "s3")
        logger.info(f"Initializing storage backend: {backend}")

        if backend == "s3":
            from pattern_stack.atoms.storage.backends.s3 import S3Storage
            _storage_instance = S3Storage(settings)
        else:
            raise RuntimeError(
                f"Unknown storage backend: {backend}. "
                f"Currently supported: 's3'"
            )

        logger.info("Storage backend initialized")

    return _storage_instance


def reset_storage() -> None:
    """Reset storage instance (primarily for testing).

    Clears the singleton instance, forcing re-initialization
    on next get_storage() call.
    """
    global _storage_instance
    _storage_instance = None
```

**Reference**: `pattern_stack/atoms/cache/factory.py:1-65`

**Tests**:
- Test `get_storage()` returns S3Storage instance
- Test singleton behavior (same instance on multiple calls)
- Test `reset_storage()` creates new instance
- Test unknown backend raises RuntimeError
- Test settings injection via monkeypatch

### Task 2: Create Routing Module

**File**: `pattern_stack/atoms/storage/routing.py`

**Action**: Implement bucket routing and S3 key generation with category-based organization

**Implementation Guidance**:
```python
"""Bucket routing and S3 key generation for storage subsystem.

Provides category-based bucket resolution and key generation with:
- Category to bucket mapping via STORAGE_BUCKET_MAPPINGS
- S3 key generation with optional UUID for uniqueness
- Filename sanitization for S3 compatibility
"""

from __future__ import annotations

import re
import uuid
from typing import TYPE_CHECKING

from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.logging import get_logger

if TYPE_CHECKING:
    pass

logger = get_logger(__name__)


class BucketRouter:
    """Handles category-based bucket routing for storage operations."""

    @staticmethod
    def resolve_bucket(category: str) -> str:
        """Resolve bucket name from category.

        Args:
            category: Storage category (e.g., "attachments", "templates")

        Returns:
            str: Bucket name for the category

        Raises:
            ValueError: If category is not in STORAGE_BUCKET_MAPPINGS
        """
        settings = get_settings()
        mappings = getattr(settings, "STORAGE_BUCKET_MAPPINGS", {})

        if category not in mappings:
            raise ValueError(
                f"Unknown storage category: {category}. "
                f"Valid categories: {list(mappings.keys())}"
            )

        bucket = mappings[category]
        logger.debug(f"Resolved category '{category}' to bucket '{bucket}'")
        return bucket

    @staticmethod
    def generate_key(
        category: str,
        filename: str,
        unique: bool = True
    ) -> str:
        """Generate S3 key with category prefix and optional UUID.

        Args:
            category: Storage category for prefix
            filename: Original filename (will be sanitized)
            unique: If True, include UUID in path for uniqueness

        Returns:
            str: S3 key in format:
                - "{category}/{uuid}/{filename}" if unique=True
                - "{category}/{filename}" if unique=False
        """
        sanitized = BucketRouter._sanitize_filename(filename)

        if unique:
            unique_id = str(uuid.uuid4())
            key = f"{category}/{unique_id}/{sanitized}"
        else:
            key = f"{category}/{sanitized}"

        logger.debug(f"Generated key: {key}")
        return key

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        """Sanitize filename for S3 compatibility.

        Removes or replaces unsafe characters:
        - Spaces → underscores
        - Special characters → removed or replaced
        - Multiple underscores → single underscore

        Args:
            filename: Original filename

        Returns:
            str: Sanitized filename safe for S3
        """
        # Replace spaces with underscores
        sanitized = filename.replace(" ", "_")

        # Remove unsafe characters (keep alphanumeric, dash, underscore, dot)
        sanitized = re.sub(r"[^a-zA-Z0-9._-]", "", sanitized)

        # Collapse multiple underscores
        sanitized = re.sub(r"_{2,}", "_", sanitized)

        # Remove leading/trailing underscores or dots
        sanitized = sanitized.strip("_.")

        # Ensure not empty
        if not sanitized:
            sanitized = "file"

        return sanitized


# Convenience functions for direct usage
def resolve_bucket(category: str) -> str:
    """Convenience function for bucket resolution."""
    return BucketRouter.resolve_bucket(category)


def generate_key(
    category: str,
    filename: str,
    unique: bool = True
) -> str:
    """Convenience function for key generation."""
    return BucketRouter.generate_key(category, filename, unique)
```

**Reference**: No direct equivalent (new functionality)

**Tests**:
- Test `resolve_bucket()` with valid categories
- Test unknown category raises ValueError
- Test `generate_key()` with unique=True includes UUID (validate format)
- Test `generate_key()` with unique=False excludes UUID
- Test filename sanitization: spaces, special chars, multiple underscores
- Test empty filename edge case
- Test various filename patterns (extensions, dots, dashes)

### Task 3: Create Factory Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_factory.py`

**Action**: Create comprehensive unit tests for factory module

**Implementation Guidance**:
```python
"""Factory selection tests for storage subsystem."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.storage.factory import get_storage, reset_storage


@pytest.mark.asyncio
async def test_factory_returns_s3_storage() -> None:
    """Test factory defaults to S3 backend."""
    reset_storage()
    storage = get_storage()
    # S3Storage should be returned
    assert storage is not None
    assert hasattr(storage, "upload")
    assert hasattr(storage, "download")


@pytest.mark.asyncio
async def test_factory_singleton_behavior() -> None:
    """Test factory returns same instance on multiple calls."""
    reset_storage()
    storage1 = get_storage()
    storage2 = get_storage()
    assert storage1 is storage2


@pytest.mark.asyncio
async def test_factory_reset() -> None:
    """Test reset_storage creates new instance."""
    reset_storage()
    storage1 = get_storage()
    reset_storage()
    storage2 = get_storage()
    assert storage1 is not storage2


@pytest.mark.asyncio
async def test_factory_unknown_backend_raises_error(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test unknown backend raises RuntimeError."""
    from pattern_stack.atoms.config.settings import Settings

    reset_storage()

    # Mock settings to return unknown backend
    def mock_get_settings():
        settings = Settings()
        settings.STORAGE_BACKEND = "unknown"
        return settings

    import pattern_stack.atoms.storage.factory
    monkeypatch.setattr(
        pattern_stack.atoms.storage.factory,
        "get_settings",
        mock_get_settings
    )

    with pytest.raises(RuntimeError, match="Unknown storage backend: unknown"):
        get_storage()
```

**Reference**: `pattern_stack/__tests__/atoms/cache/test_factory.py`

**Tests**:
- Factory returns S3Storage by default
- Singleton returns same instance
- Reset creates new instance
- Unknown backend raises RuntimeError with clear message
- Settings injection works (via monkeypatch)

### Task 4: Create Routing Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_routing.py`

**Action**: Create comprehensive unit tests for routing logic

**Implementation Guidance**:
```python
"""Routing and key generation tests for storage subsystem."""

from __future__ import annotations

import re
import pytest

from pattern_stack.atoms.storage.routing import (
    BucketRouter,
    generate_key,
    resolve_bucket,
)


class TestBucketRouting:
    """Test suite for bucket resolution."""

    @pytest.mark.parametrize(
        "category,expected_bucket",
        [
            ("attachments", "uploads"),
            ("templates", "sales-patterns"),
            ("exports", "sales-patterns"),
            ("system", "sales-patterns"),
            ("test", "test-data"),
        ],
    )
    def test_resolve_bucket_valid_categories(
        self, category: str, expected_bucket: str
    ) -> None:
        """Test bucket resolution for valid categories."""
        bucket = resolve_bucket(category)
        assert bucket == expected_bucket

    def test_resolve_bucket_unknown_category_raises_error(self) -> None:
        """Test unknown category raises ValueError."""
        with pytest.raises(ValueError, match="Unknown storage category: invalid"):
            resolve_bucket("invalid")


class TestKeyGeneration:
    """Test suite for S3 key generation."""

    def test_generate_key_with_unique_includes_uuid(self) -> None:
        """Test unique=True includes UUID in path."""
        key = generate_key("attachments", "document.pdf", unique=True)

        # Format: attachments/{uuid}/document.pdf
        parts = key.split("/")
        assert len(parts) == 3
        assert parts[0] == "attachments"
        assert parts[2] == "document.pdf"

        # Validate UUID format (8-4-4-4-12)
        uuid_pattern = re.compile(
            r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
        )
        assert uuid_pattern.match(parts[1])

    def test_generate_key_without_unique_excludes_uuid(self) -> None:
        """Test unique=False excludes UUID from path."""
        key = generate_key("templates", "template.xlsx", unique=False)

        # Format: templates/template.xlsx
        assert key == "templates/template.xlsx"

    @pytest.mark.parametrize(
        "filename,expected",
        [
            ("document.pdf", "document.pdf"),
            ("my document.pdf", "my_document.pdf"),
            ("file  with   spaces.txt", "file_with_spaces.txt"),
            ("special!@#$%chars.doc", "specialchars.doc"),
            ("file-with-dashes.pdf", "file-with-dashes.pdf"),
            ("file_with_underscores.pdf", "file_with_underscores.pdf"),
            ("UPPERCASE.PDF", "UPPERCASE.PDF"),
            ("", "file"),
            ("___dots...pdf", "dots.pdf"),
        ],
    )
    def test_filename_sanitization(self, filename: str, expected: str) -> None:
        """Test filename sanitization handles various cases."""
        key = generate_key("test", filename, unique=False)
        assert key == f"test/{expected}"

    def test_generate_key_preserves_file_extension(self) -> None:
        """Test file extensions are preserved after sanitization."""
        key = generate_key("test", "my file.PDF", unique=False)
        assert key.endswith(".PDF")

    def test_generate_key_different_categories(self) -> None:
        """Test key generation works for different categories."""
        key1 = generate_key("attachments", "file.pdf", unique=False)
        key2 = generate_key("templates", "file.pdf", unique=False)

        assert key1 == "attachments/file.pdf"
        assert key2 == "templates/file.pdf"
```

**Reference**: No direct equivalent (new module), follows pytest best practices

**Tests**:
- Parametrized test for all default bucket mappings
- Unknown category raises ValueError with clear message
- Unique=True generates valid UUID in path
- Unique=False generates simple path
- Filename sanitization handles: spaces, special chars, multiple spaces/underscores
- File extensions preserved
- Empty filename handled gracefully
- Different categories produce different prefixes

## File Changes

### Files to Create

#### `pattern_stack/atoms/storage/factory.py`
**Why**: Core factory module for singleton storage instance management

**Structure**:
```python
# Imports
from __future__ import annotations
from typing import TYPE_CHECKING
# ... imports ...

# Global singleton
_storage_instance: StorageBase | None = None

# Factory function
def get_storage() -> StorageBase:
    # Lazy initialization with backend selection
    pass

# Reset function
def reset_storage() -> None:
    # Clear singleton for testing
    pass
```

**Pattern**: Based on `pattern_stack/atoms/cache/factory.py`

**Lines**: ~65 lines

**Complexity**: Low (mirrors existing pattern)

#### `pattern_stack/atoms/storage/routing.py`
**Why**: Bucket routing and key generation logic

**Structure**:
```python
# Imports
from __future__ import annotations
import re, uuid
# ... imports ...

# BucketRouter class
class BucketRouter:
    @staticmethod
    def resolve_bucket(category: str) -> str:
        pass

    @staticmethod
    def generate_key(category, filename, unique) -> str:
        pass

    @staticmethod
    def _sanitize_filename(filename: str) -> str:
        pass

# Convenience functions
def resolve_bucket(category: str) -> str:
    pass

def generate_key(...) -> str:
    pass
```

**Pattern**: New module (no direct equivalent)

**Lines**: ~120 lines

**Complexity**: Medium (regex sanitization, UUID generation)

#### `pattern_stack/__tests__/atoms/storage/test_factory.py`
**Why**: Unit tests for factory module

**Structure**:
```python
# Test imports
import pytest
from pattern_stack.atoms.storage.factory import get_storage, reset_storage

# Test functions
@pytest.mark.asyncio
async def test_factory_returns_s3_storage(): ...

@pytest.mark.asyncio
async def test_factory_singleton_behavior(): ...

@pytest.mark.asyncio
async def test_factory_reset(): ...

@pytest.mark.asyncio
async def test_factory_unknown_backend_raises_error(): ...
```

**Pattern**: Based on `pattern_stack/__tests__/atoms/cache/test_factory.py`

**Lines**: ~80 lines

**Complexity**: Low (straightforward unit tests)

#### `pattern_stack/__tests__/atoms/storage/test_routing.py`
**Why**: Unit tests for routing logic

**Structure**:
```python
# Test imports
import pytest
from pattern_stack.atoms.storage.routing import BucketRouter, resolve_bucket, generate_key

# Test classes
class TestBucketRouting:
    @pytest.mark.parametrize(...)
    def test_resolve_bucket_valid_categories(): ...

    def test_resolve_bucket_unknown_category_raises_error(): ...

class TestKeyGeneration:
    def test_generate_key_with_unique_includes_uuid(): ...

    def test_generate_key_without_unique_excludes_uuid(): ...

    @pytest.mark.parametrize(...)
    def test_filename_sanitization(): ...

    # ... more tests ...
```

**Pattern**: Parametrized tests for comprehensive coverage

**Lines**: ~150 lines

**Complexity**: Medium (UUID validation, regex patterns)

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/storage/test_factory.py`

**Test Cases**:

1. **Factory returns S3Storage**
   - Setup: Reset storage instance
   - Action: Call `get_storage()`
   - Assert: Instance has required methods (upload, download)

2. **Singleton behavior**
   - Setup: Reset storage instance
   - Action: Call `get_storage()` twice
   - Assert: Same instance returned (use `is` comparison)

3. **Reset creates new instance**
   - Setup: Get instance, reset, get again
   - Action: Compare instances
   - Assert: Different instances after reset

4. **Unknown backend raises error**
   - Setup: Mock settings with invalid backend
   - Action: Call `get_storage()`
   - Assert: RuntimeError with "Unknown storage backend" message

5. **Settings injection via monkeypatch**
   - Setup: Mock `get_settings()` to return custom settings
   - Action: Call `get_storage()`
   - Assert: Backend selected based on mocked settings

**File**: `pattern_stack/__tests__/atoms/storage/test_routing.py`

**Test Cases**:

1. **Resolve bucket for valid categories** (parametrized)
   - Setup: Category from default mappings
   - Action: Call `resolve_bucket(category)`
   - Assert: Correct bucket name returned

2. **Unknown category raises ValueError**
   - Setup: Invalid category string
   - Action: Call `resolve_bucket("invalid")`
   - Assert: ValueError with category name in message

3. **Generate key with unique=True**
   - Setup: Category, filename, unique=True
   - Action: Call `generate_key()`
   - Assert: Format is `{category}/{uuid}/{filename}`, UUID is valid format

4. **Generate key with unique=False**
   - Setup: Category, filename, unique=False
   - Action: Call `generate_key()`
   - Assert: Format is `{category}/{filename}`, no UUID

5. **Filename sanitization** (parametrized)
   - Setup: Various problematic filenames
   - Action: Call `generate_key()` with unique=False
   - Assert: Sanitized filename matches expected pattern

6. **File extension preservation**
   - Setup: Filename with extension
   - Action: Sanitize
   - Assert: Extension still present in result

7. **Empty filename handling**
   - Setup: Empty string filename
   - Action: Call `generate_key()`
   - Assert: Default "file" used

### Edge Cases

1. **Empty bucket mappings**
   - Scenario: Settings has empty STORAGE_BUCKET_MAPPINGS dict
   - Expected: resolve_bucket() raises ValueError for any category
   - Test: Mock settings with empty dict

2. **Filename with only special characters**
   - Scenario: Filename like "!@#$%.txt"
   - Expected: Sanitizes to ".txt" → "file.txt" (adds "file" prefix)
   - Test: Parametrized test case

3. **Very long filename**
   - Scenario: Filename exceeding S3 limits (consider future enhancement)
   - Expected: Currently no truncation (may add in future)
   - Test: Document behavior for now

4. **Unicode characters in filename**
   - Scenario: Filename with emoji or non-ASCII chars
   - Expected: Removed by regex `[^a-zA-Z0-9._-]`
   - Test: Parametrized test case

5. **Concurrent get_storage() calls**
   - Scenario: Multiple threads/tasks call get_storage() simultaneously
   - Expected: Singleton pattern may have race condition (acceptable for now)
   - Test: Document limitation (consider thread lock in future)

## Dependencies

### Existing Dependencies Used
- `aioboto3>=13.0.0`: Used by S3Storage backend (from BE-156)
- Python standard library:
  - `uuid`: For UUID generation in key paths
  - `re`: For filename sanitization regex
  - `typing`: For type hints
  - `functools`: For potential caching (not used yet)

### New Dependencies Needed
None - all required dependencies already added in BE-155.

### Internal Dependencies
- `pattern_stack.atoms.config.settings.get_settings`: Access configuration singleton
- `pattern_stack.atoms.shared.logging.get_logger`: Logging infrastructure
- `pattern_stack.atoms.storage.base.StorageBase`: Abstract base (from BE-155)
- `pattern_stack.atoms.storage.backends.s3.S3Storage`: S3 implementation (from BE-156)

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run storage-specific tests
pytest pattern_stack/__tests__/atoms/storage/test_factory.py -v
pytest pattern_stack/__tests__/atoms/storage/test_routing.py -v

# Run all storage tests
pytest pattern_stack/__tests__/atoms/storage/ -v

# Run with coverage (95%+ required)
pytest pattern_stack/__tests__/atoms/storage/ --cov=pattern_stack/atoms/storage --cov-report=term-missing

# Run type checking
mypy pattern_stack/atoms/storage/factory.py
mypy pattern_stack/atoms/storage/routing.py

# Run linting
ruff check pattern_stack/atoms/storage/factory.py
ruff check pattern_stack/atoms/storage/routing.py

# Run all quality checks
make test-unit
make typecheck
make lint

# Full CI pipeline
make ci
```

All commands must pass with zero errors. Coverage must be 95%+ for factory and routing modules.

## Implementation Notes

### Important Gotchas

1. **TYPE_CHECKING Imports**: Use `if TYPE_CHECKING:` for StorageBase import in factory.py to avoid circular dependencies during runtime. The import is only needed for type hints.

2. **Settings Caching**: `get_settings()` is already cached via `@lru_cache`, so calling it multiple times is efficient. No need to cache settings instance locally.

3. **Global Singleton Thread Safety**: The current singleton pattern is not thread-safe. For Pattern Stack's async-first design with single-threaded event loop, this is acceptable. If multi-threaded access needed in future, add thread lock.

4. **Deferred Backend Imports**: Import backend classes inside `get_storage()` function, not at module level. This prevents import errors if backend dependencies are missing.

5. **Bucket Mappings from BE-155**: The default mappings are defined in StorageSettings (BE-155). Ensure those settings exist before implementing factory.

6. **UUID Format**: Use `str(uuid.uuid4())` for standard UUID4 format with hyphens. This is the most common S3 key pattern.

7. **Filename Sanitization Regex**: The pattern `[^a-zA-Z0-9._-]` removes all characters except alphanumeric, dots, underscores, and hyphens. This is S3-safe and Windows/Unix compatible.

8. **Empty Filename Fallback**: Always provide fallback ("file") for empty filenames after sanitization to avoid empty S3 keys.

### Performance Considerations

1. **Singleton Performance**: Singleton pattern avoids repeated S3 client initialization, which is expensive (connection pools, credential loading).

2. **Regex Compilation**: The sanitization regex is compiled on each call. For high-throughput scenarios, consider compiling once at module level:
   ```python
   _UNSAFE_CHARS = re.compile(r"[^a-zA-Z0-9._-]")
   ```

3. **UUID Generation**: `uuid.uuid4()` is fast (~1μs) and doesn't require I/O or crypto operations.

4. **Settings Access**: `get_settings()` uses `@lru_cache` so repeated calls are O(1) dictionary lookups.

### Security Considerations

1. **Path Traversal Prevention**: Sanitization removes `..` and `/` characters, preventing path traversal attacks in S3 keys.

2. **Injection Prevention**: By removing special characters, we prevent S3 key injection or unusual bucket access patterns.

3. **Credential Management**: Factory delegates credential handling to S3Storage backend (BE-156), which loads from settings. Never log or expose credentials.

4. **Bucket Access Control**: Routing ensures files go to intended buckets via category mapping. Applications cannot arbitrarily specify buckets.

### Future Enhancements

1. **Additional Backends**: When adding filesystem or Azure backends, update `get_storage()` backend selection logic:
   ```python
   elif backend == "filesystem":
       from pattern_stack.atoms.storage.backends.filesystem import FilesystemStorage
       _storage_instance = FilesystemStorage(settings)
   ```

2. **Key Prefix Customization**: Add optional prefix parameter to `generate_key()` for tenant isolation or environment separation.

3. **Filename Length Limits**: Add truncation logic for very long filenames (S3 key limit is 1024 bytes).

4. **Advanced Sanitization**: Support Unicode normalization or transliteration for international filenames.

5. **Bucket Validation**: Add health check to verify bucket existence during factory initialization.

## References

### Code References
- `pattern_stack/atoms/cache/factory.py:1-65` - Factory singleton pattern
- `pattern_stack/atoms/cache/base.py:19-101` - ABC pattern
- `pattern_stack/atoms/shared/events/factory.py` - Alternative factory pattern
- `pattern_stack/__tests__/atoms/cache/test_factory.py` - Test pattern

### Documentation
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Subsystem guidelines
- `CLAUDE.md` - Project overview and architecture rules
- Linear BE-154 - Parent epic context
- Linear BE-155 - Foundation (StorageBase, StorageSettings)
- Linear BE-156 - S3 backend (S3Storage class)

## Estimated Effort
**Medium** - Approximately 3-4 hours

**Breakdown**:
- Factory module (1 hour): Straightforward singleton following cache pattern
- Routing module (1.5 hours): Bucket mapping, key generation, filename sanitization
- Factory tests (0.5 hours): Mirror cache tests with storage specifics
- Routing tests (1 hour): Comprehensive parametrized tests for sanitization edge cases

**Complexity Factors**:
- Low: Factory (mirrors existing pattern exactly)
- Medium: Routing (new functionality, regex sanitization, UUID handling)
- Low: Testing (standard pytest patterns)

## Ready for Implementation
This spec is complete and ready for `/implement` workflow.

**Implementation sequence**:
1. Ensure BE-155 (foundation) and BE-156 (S3 backend) are completed first
2. Follow TDD: write tests first, implement to pass tests
3. Run validation commands iteratively
4. Achieve 95%+ coverage before marking complete

**Next steps after BE-158**:
- BE-159: Public API & Integration (exports factory and routing)
- BE-160: Integration tests with MinIO
