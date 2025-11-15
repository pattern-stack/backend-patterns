# Task: Storage Infrastructure - Factory Pattern & Bucket Routing

## Metadata
- **Issue**: `BE-158`
- **Epic**: `BE-154` (Storage Infrastructure Subsystem)
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15
- **Team**: BE (Backend Engineering)
- **Layer**: Atoms (Infrastructure Subsystem)

## Issue Context

### Problem Statement
Pattern Stack needs a storage infrastructure subsystem following the established infrastructure pattern (atoms/cache/, atoms/shared/events/). The storage subsystem must provide:
- Factory pattern for backend selection (Local, MinIO, S3)
- Singleton instance management with `get_storage()`
- Bucket-based routing for organizing files by type
- Swappable backends selected via configuration
- Clean Protocol-based interface

Currently, there is NO storage subsystem in the codebase. Applications that need file storage (ActivityProcessing workflow for voice/file uploads, document management) have no framework-provided solution.

### Solution Approach
Implement a factory pattern with bucket routing following the exact architecture pattern established by `atoms/cache/` and `atoms/shared/events/`:

**Core Components**:
1. **Factory Function**: `get_storage()` - Returns configured singleton instance
2. **Bucket Routing**: Route files to buckets based on file type/category
3. **Backend Selection**: Configuration-driven backend instantiation
4. **Singleton Pattern**: Global instance with `reset_storage()` for testing

**Bucket Routing Strategy**:
- `activities/voice` - Voice recordings
- `activities/files` - Document attachments
- `transcripts` - Transcription outputs
- `temp` - Temporary uploads
- Default bucket fallback

### Success Criteria
- ✅ `get_storage()` factory function returns singleton instance
- ✅ `reset_storage()` clears singleton for testing
- ✅ Bucket routing maps file types to storage paths
- ✅ Backend selection via `STORAGE_BACKEND` setting
- ✅ Settings integration (STORAGE_BACKEND, STORAGE_LOCAL_PATH, MINIO_*)
- ✅ Error handling for missing backends
- ✅ Type-safe with mypy --strict
- ✅ 80%+ test coverage
- ✅ Zero breaking changes to StorageBase protocol

## Codebase Analysis

### Reference Pattern: Cache Factory

**File**: `pattern_stack/atoms/cache/factory.py`

**Key Patterns to Replicate**:

```python
from pattern_stack.atoms.cache.base import CacheBase

logger = get_logger(__name__)
_cache_instance: CacheBase | None = None

def get_cache() -> CacheBase:
    """Get the configured cache instance (singleton)."""
    global _cache_instance

    if _cache_instance is None:
        settings = get_settings()
        backend = getattr(settings, "CACHE_BACKEND", "memory")
        enable_metrics = getattr(settings, "CACHE_METRICS_ENABLED", False)
        logger.info(f"Initializing cache backend: {backend} (metrics: {enable_metrics})")

        if backend == "redis" and getattr(settings, "REDIS_URL", None):
            from pattern_stack.atoms.cache.backends.redis import RedisCache
            _cache_instance = RedisCache(url=settings.REDIS_URL, enable_metrics=enable_metrics)
        else:
            from pattern_stack.atoms.cache.backends.memory import MemoryCache
            _cache_instance = MemoryCache(max_size=getattr(settings, "CACHE_MAX_SIZE", 10000), ...)

        logger.info("Cache backend initialized")

    return _cache_instance

def reset_cache() -> None:
    """Reset cache instance (primarily for testing)."""
    global _cache_instance
    _cache_instance = None
```

**Design Principles**:
1. Lazy initialization (only create on first use)
2. Settings-driven backend selection
3. Logging at initialization
4. Type-safe return (CacheBase protocol)
5. Reset function for test isolation

### Reference Pattern: Events Factory

**File**: `pattern_stack/atoms/shared/events/factory.py`

**Additional Patterns**:

```python
def get_event_store() -> EventStore:
    """Get the configured event store instance (singleton)."""
    global _event_store

    if _event_store is None:
        from pattern_stack.atoms.config.settings import get_settings
        settings = get_settings()
        backend = getattr(settings, "EVENT_BACKEND", "database")
        logger.info(f"Initializing event store with backend: {backend}")

        if backend == "database":
            # Complex initialization with session factory
            ...
        elif backend == "memory":
            ...
        else:
            raise ValueError(f"Unknown event backend: {backend}. Valid options are: 'database', 'memory'")

        logger.info(f"Event store initialized with {backend} backend")

    return _event_store
```

**Key Insights**:
- Explicit error messages for unknown backends
- List valid options in error message
- Separate logger.info for start and completion

### Existing Storage Code

**File**: `pattern_stack/atoms/storage/base.py` (assumed to exist from BE-154)

**Expected Protocol**:
```python
class StorageBase(Protocol):
    """Abstract protocol for storage backends."""

    async def upload(self, file: BinaryIO, path: str, bucket: str | None = None) -> str:
        """Upload file and return storage URL."""
        ...

    async def download(self, path: str, bucket: str | None = None) -> bytes:
        """Download file contents."""
        ...

    async def delete(self, path: str, bucket: str | None = None) -> bool:
        """Delete file. Returns True if deleted."""
        ...

    async def get_url(self, path: str, bucket: str | None = None, expires_in: int = 3600) -> str:
        """Get presigned/public URL for file."""
        ...

    async def health_check(self) -> bool:
        """Check if storage backend is healthy."""
        ...
```

### Bucket Routing Requirements

**Use Cases** (from ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md):

1. **Voice Activity Uploads**:
   - File type: `.wav`, `.mp3`, `.m4a`
   - Bucket: `activities/voice`
   - Example: `activities/voice/2024-11-15/123e4567.wav`

2. **File Activity Uploads**:
   - File type: `.pdf`, `.docx`, `.txt`
   - Bucket: `activities/files`
   - Example: `activities/files/2024-11-15/meeting-notes.pdf`

3. **Transcription Outputs**:
   - File type: `.json`
   - Bucket: `transcripts`
   - Example: `transcripts/2024-11-15/123e4567.json`

4. **Temporary Uploads**:
   - File type: Any
   - Bucket: `temp`
   - TTL: 24 hours
   - Example: `temp/upload-xyz.tmp`

**Routing Logic**:
```python
def get_bucket_for_activity_type(activity_type: str) -> str:
    """Map activity types to storage buckets."""
    mapping = {
        "voice": "activities/voice",
        "file": "activities/files",
        "text": "activities/text",  # May not use storage
    }
    return mapping.get(activity_type, "activities/default")

def get_bucket_for_file_extension(extension: str) -> str:
    """Map file extensions to storage buckets."""
    extension = extension.lower().lstrip(".")

    voice_extensions = {"wav", "mp3", "m4a", "ogg", "flac"}
    document_extensions = {"pdf", "docx", "txt", "doc", "xlsx"}

    if extension in voice_extensions:
        return "activities/voice"
    elif extension in document_extensions:
        return "activities/files"
    else:
        return "activities/default"
```

### Settings Configuration

**Expected Settings** (from INFRASTRUCTURE-SUBSYSTEMS.md pattern):

```python
# pattern_stack/atoms/config/settings.py

class Settings(BaseSettings):
    # Storage Backend Selection
    STORAGE_BACKEND: str = Field(default="local", description="Storage backend: 'local', 'minio', 's3'")

    # Local Storage Settings
    STORAGE_LOCAL_PATH: str = Field(default="./storage", description="Base path for local storage")

    # MinIO Settings (S3-compatible)
    MINIO_ENDPOINT: str | None = Field(default=None, description="MinIO endpoint URL")
    MINIO_ACCESS_KEY: str | None = Field(default=None, description="MinIO access key")
    MINIO_SECRET_KEY: str | None = Field(default=None, description="MinIO secret key")
    MINIO_BUCKET_PREFIX: str = Field(default="pattern-stack", description="Bucket name prefix")
    MINIO_SECURE: bool = Field(default=False, description="Use HTTPS for MinIO")

    # S3 Settings (AWS)
    AWS_REGION: str | None = Field(default=None, description="AWS region")
    AWS_ACCESS_KEY_ID: str | None = Field(default=None, description="AWS access key")
    AWS_SECRET_ACCESS_KEY: str | None = Field(default=None, description="AWS secret key")
    S3_BUCKET_PREFIX: str = Field(default="pattern-stack", description="S3 bucket prefix")

    # Storage Behavior
    STORAGE_DEFAULT_BUCKET: str = Field(default="default", description="Default bucket name")
    STORAGE_URL_EXPIRY: int = Field(default=3600, description="Presigned URL expiry in seconds")
```

### Architectural Constraints

1. **Infrastructure Subsystem Pattern**: Follow atoms/cache/ and atoms/shared/events/ exactly
2. **Layer Isolation**: Atoms can only import from other atoms (preferably shared/)
3. **Type Safety**: Must pass mypy --strict
4. **Testing**: 80% minimum coverage
5. **Backward Compatibility**: Once released, protocol is frozen
6. **No Business Logic**: Pure infrastructure, no domain knowledge

## Implementation Plan

### Phase 1: Factory Function Implementation

**Why**: Provide singleton access to storage backend via factory pattern, following cache/events precedent.

**File**: `pattern_stack/atoms/storage/factory.py` (create new file)

**Tasks**:

1. **Add Module Imports**
   ```python
   """Factory for selecting and configuring the storage backend.

   This mirrors the pattern used by atoms/cache/factory.py and atoms/shared/events/factory.py:
   - Lazy, settings-driven backend selection
   - Singleton instance with reset() helper for tests
   - Bucket routing for file organization
   """

   from __future__ import annotations

   from typing import TYPE_CHECKING

   from pattern_stack.atoms.config.settings import get_settings
   from pattern_stack.atoms.shared.logging import get_logger

   if TYPE_CHECKING:
       from pattern_stack.atoms.storage.base import StorageBase

   logger = get_logger(__name__)

   _storage_instance: StorageBase | None = None
   ```

2. **Implement get_storage() Function**
   ```python
   def get_storage() -> StorageBase:
       """Get the configured storage instance (singleton).

       This function returns the appropriate storage backend based on
       the STORAGE_BACKEND setting. It uses a singleton pattern to ensure
       only one instance exists per backend configuration.

       Returns:
           The configured StorageBase instance

       Raises:
           ValueError: If the configured backend is unknown
           RuntimeError: If backend initialization fails

       Example:
           >>> storage = get_storage()
           >>> url = await storage.upload(file, "activities/voice/recording.wav")
       """
       global _storage_instance

       if _storage_instance is None:
           settings = get_settings()
           backend = getattr(settings, "STORAGE_BACKEND", "local")

           logger.info(f"Initializing storage backend: {backend}")

           if backend == "local":
               from pattern_stack.atoms.storage.backends.local import LocalStorage

               _storage_instance = LocalStorage(
                   base_path=getattr(settings, "STORAGE_LOCAL_PATH", "./storage"),
                   default_bucket=getattr(settings, "STORAGE_DEFAULT_BUCKET", "default"),
                   url_expiry=getattr(settings, "STORAGE_URL_EXPIRY", 3600),
               )

           elif backend == "minio":
               from pattern_stack.atoms.storage.backends.minio import MinIOStorage

               endpoint = getattr(settings, "MINIO_ENDPOINT", None)
               if not endpoint:
                   raise RuntimeError(
                       "MinIO backend requested but MINIO_ENDPOINT not configured. "
                       "Please set MINIO_ENDPOINT in your settings."
                   )

               _storage_instance = MinIOStorage(
                   endpoint=endpoint,
                   access_key=getattr(settings, "MINIO_ACCESS_KEY", ""),
                   secret_key=getattr(settings, "MINIO_SECRET_KEY", ""),
                   bucket_prefix=getattr(settings, "MINIO_BUCKET_PREFIX", "pattern-stack"),
                   secure=getattr(settings, "MINIO_SECURE", False),
                   default_bucket=getattr(settings, "STORAGE_DEFAULT_BUCKET", "default"),
                   url_expiry=getattr(settings, "STORAGE_URL_EXPIRY", 3600),
               )

           elif backend == "s3":
               # Future implementation
               raise NotImplementedError(
                   "S3 backend is not yet implemented. "
                   "Please use 'local' or 'minio' backend."
               )

           else:
               raise ValueError(
                   f"Unknown storage backend: {backend}. "
                   f"Valid options are: 'local', 'minio'"
               )

           logger.info(f"Storage backend initialized: {backend}")

       return _storage_instance
   ```

3. **Implement reset_storage() Function**
   ```python
   def reset_storage() -> None:
       """Reset the storage instance.

       This function clears the singleton instance, forcing a new one
       to be created on the next call to get_storage(). This is
       primarily useful for testing.

       Example:
           >>> # In test teardown
           >>> reset_storage()
       """
       global _storage_instance

       if _storage_instance is not None:
           logger.debug("Resetting storage instance")
           _storage_instance = None
   ```

**Acceptance Criteria**:
- ✅ get_storage() returns singleton instance
- ✅ Backend selection via STORAGE_BACKEND setting
- ✅ Lazy initialization (only on first call)
- ✅ Appropriate logging (start + completion)
- ✅ Type hints for mypy --strict
- ✅ Clear error messages for missing config

### Phase 2: Bucket Routing Implementation

**Why**: Enable organized file storage by routing uploads to appropriate buckets based on content type.

**File**: `pattern_stack/atoms/storage/routing.py` (create new file)

**Tasks**:

1. **Define Bucket Mapping Constants**
   ```python
   """Bucket routing utilities for organizing storage.

   Provides functions to map file types, activity types, and content categories
   to appropriate storage buckets.
   """

   from __future__ import annotations

   from pathlib import Path

   # Activity type to bucket mapping
   ACTIVITY_BUCKETS = {
       "voice": "activities/voice",
       "file": "activities/files",
       "text": "activities/text",
   }

   # File extension to bucket mapping
   VOICE_EXTENSIONS = {"wav", "mp3", "m4a", "ogg", "flac", "aac"}
   DOCUMENT_EXTENSIONS = {"pdf", "docx", "doc", "txt", "xlsx", "xls", "pptx", "ppt"}
   IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "gif", "svg", "webp"}
   VIDEO_EXTENSIONS = {"mp4", "mov", "avi", "mkv", "webm"}

   DEFAULT_BUCKET = "default"
   TEMP_BUCKET = "temp"
   TRANSCRIPT_BUCKET = "transcripts"
   ```

2. **Implement Routing Functions**
   ```python
   def get_bucket_for_activity(activity_type: str) -> str:
       """Get storage bucket for an activity type.

       Args:
           activity_type: Activity type ("voice", "file", "text")

       Returns:
           Bucket path (e.g., "activities/voice")

       Example:
           >>> get_bucket_for_activity("voice")
           'activities/voice'
       """
       return ACTIVITY_BUCKETS.get(activity_type, f"activities/{DEFAULT_BUCKET}")


   def get_bucket_for_extension(filename: str) -> str:
       """Get storage bucket based on file extension.

       Args:
           filename: File name or path

       Returns:
           Bucket path based on file type

       Example:
           >>> get_bucket_for_extension("recording.wav")
           'activities/voice'
           >>> get_bucket_for_extension("document.pdf")
           'activities/files'
       """
       extension = Path(filename).suffix.lower().lstrip(".")

       if extension in VOICE_EXTENSIONS:
           return "activities/voice"
       elif extension in DOCUMENT_EXTENSIONS:
           return "activities/files"
       elif extension in IMAGE_EXTENSIONS:
           return "media/images"
       elif extension in VIDEO_EXTENSIONS:
           return "media/videos"
       else:
           return DEFAULT_BUCKET


   def get_bucket_for_content_type(content_type: str) -> str:
       """Get storage bucket based on MIME content type.

       Args:
           content_type: MIME type (e.g., "audio/wav", "application/pdf")

       Returns:
           Bucket path

       Example:
           >>> get_bucket_for_content_type("audio/wav")
           'activities/voice'
       """
       if content_type.startswith("audio/"):
           return "activities/voice"
       elif content_type.startswith("video/"):
           return "media/videos"
       elif content_type.startswith("image/"):
           return "media/images"
       elif content_type in {"application/pdf", "application/msword", "text/plain"}:
           return "activities/files"
       else:
           return DEFAULT_BUCKET


   def get_temp_bucket() -> str:
       """Get bucket for temporary uploads.

       Returns:
           Temporary bucket path
       """
       return TEMP_BUCKET


   def get_transcript_bucket() -> str:
       """Get bucket for transcription outputs.

       Returns:
           Transcript bucket path
       """
       return TRANSCRIPT_BUCKET
   ```

3. **Add Path Generation Utilities**
   ```python
   from datetime import datetime
   from uuid import uuid4


   def generate_storage_path(
       filename: str,
       bucket: str | None = None,
       prefix: str | None = None,
       add_date: bool = True,
       preserve_name: bool = False,
   ) -> tuple[str, str]:
       """Generate organized storage path.

       Args:
           filename: Original filename
           bucket: Bucket name (auto-detected if None)
           prefix: Optional path prefix
           add_date: Add YYYY-MM-DD date folder
           preserve_name: Keep original filename (otherwise use UUID)

       Returns:
           Tuple of (bucket, path)

       Example:
           >>> generate_storage_path("recording.wav")
           ('activities/voice', '2024-11-15/a1b2c3d4.wav')
           >>> generate_storage_path("notes.pdf", preserve_name=True)
           ('activities/files', '2024-11-15/notes.pdf')
       """
       # Auto-detect bucket if not provided
       if bucket is None:
           bucket = get_bucket_for_extension(filename)

       # Extract extension
       extension = Path(filename).suffix

       # Generate filename
       if preserve_name:
           name = Path(filename).name
       else:
           name = f"{uuid4().hex}{extension}"

       # Build path components
       path_parts = []
       if prefix:
           path_parts.append(prefix)
       if add_date:
           path_parts.append(datetime.utcnow().strftime("%Y-%m-%d"))
       path_parts.append(name)

       path = "/".join(path_parts)

       return bucket, path
   ```

**Acceptance Criteria**:
- ✅ Activity type → bucket mapping
- ✅ File extension → bucket mapping
- ✅ MIME type → bucket mapping
- ✅ Path generation with date folders
- ✅ UUID-based filenames (default)
- ✅ Preserve original names (optional)
- ✅ Type-safe functions

### Phase 3: Factory Integration with Routing

**Why**: Integrate bucket routing into factory pattern for seamless usage.

**File**: `pattern_stack/atoms/storage/__init__.py` (update)

**Tasks**:

1. **Export Public API**
   ```python
   """Storage subsystem - provides file storage with swappable backends.

   Public API:
   - StorageBase: abstract contract for storage backends
   - get_storage(): obtain the configured storage instance (singleton)
   - reset_storage(): reset the singleton (primarily for tests)
   - Bucket routing helpers (get_bucket_for_activity, get_bucket_for_extension, etc.)
   """

   from __future__ import annotations

   from pattern_stack.atoms.storage.base import StorageBase
   from pattern_stack.atoms.storage.factory import get_storage, reset_storage
   from pattern_stack.atoms.storage.routing import (
       ACTIVITY_BUCKETS,
       DEFAULT_BUCKET,
       TEMP_BUCKET,
       TRANSCRIPT_BUCKET,
       generate_storage_path,
       get_bucket_for_activity,
       get_bucket_for_content_type,
       get_bucket_for_extension,
       get_temp_bucket,
       get_transcript_bucket,
   )

   __all__ = [
       # Core
       "StorageBase",
       "get_storage",
       "reset_storage",
       # Routing
       "get_bucket_for_activity",
       "get_bucket_for_extension",
       "get_bucket_for_content_type",
       "get_temp_bucket",
       "get_transcript_bucket",
       "generate_storage_path",
       # Constants
       "ACTIVITY_BUCKETS",
       "DEFAULT_BUCKET",
       "TEMP_BUCKET",
       "TRANSCRIPT_BUCKET",
   ]
   ```

2. **Add Convenience Helper (Optional)**
   ```python
   # In factory.py, add convenience function

   async def upload_file(
       file: BinaryIO,
       filename: str,
       bucket: str | None = None,
       **kwargs: Any,
   ) -> str:
       """Convenience function to upload a file with auto-routing.

       Args:
           file: File-like object to upload
           filename: Original filename
           bucket: Optional bucket override (auto-detected if None)
           **kwargs: Additional arguments for generate_storage_path

       Returns:
           Storage URL

       Example:
           >>> url = await upload_file(audio_file, "recording.wav")
       """
       from pattern_stack.atoms.storage.routing import generate_storage_path

       bucket_name, path = generate_storage_path(filename, bucket=bucket, **kwargs)
       storage = get_storage()
       return await storage.upload(file, path, bucket=bucket_name)
   ```

**Acceptance Criteria**:
- ✅ Clean __init__.py exports
- ✅ Optional convenience function
- ✅ Complete __all__ list
- ✅ Comprehensive module docstring

### Phase 4: Settings Integration

**Why**: Add storage-specific settings following the pattern from cache/events subsystems.

**File**: `pattern_stack/atoms/config/settings.py` (update)

**Tasks**:

1. **Add Storage Settings Block**
   - Location: After cache settings (around line 150)
   - Action: Add storage configuration section
   ```python
   # Storage Backend Configuration
   STORAGE_BACKEND: str = Field(
       default="local",
       description="Storage backend: 'local' (filesystem), 'minio' (S3-compatible), 's3' (AWS)"
   )

   # Local Storage Settings
   STORAGE_LOCAL_PATH: str = Field(
       default="./storage",
       description="Base directory for local file storage"
   )

   # MinIO Settings (S3-compatible object storage)
   MINIO_ENDPOINT: str | None = Field(
       default=None,
       description="MinIO server endpoint (e.g., 'localhost:9000')"
   )
   MINIO_ACCESS_KEY: str | None = Field(
       default=None,
       description="MinIO access key ID"
   )
   MINIO_SECRET_KEY: str | None = Field(
       default=None,
       description="MinIO secret access key"
   )
   MINIO_BUCKET_PREFIX: str = Field(
       default="pattern-stack",
       description="Prefix for MinIO bucket names"
   )
   MINIO_SECURE: bool = Field(
       default=False,
       description="Use HTTPS for MinIO connections"
   )

   # Storage Behavior
   STORAGE_DEFAULT_BUCKET: str = Field(
       default="default",
       description="Default bucket for storage operations"
   )
   STORAGE_URL_EXPIRY: int = Field(
       default=3600,
       description="Presigned URL expiration time in seconds"
   )
   ```

2. **Update .env.example**
   ```bash
   # Storage Configuration
   STORAGE_BACKEND=local  # local, minio, s3
   STORAGE_LOCAL_PATH=./storage

   # MinIO Settings (for minio backend)
   MINIO_ENDPOINT=localhost:9000
   MINIO_ACCESS_KEY=minioadmin
   MINIO_SECRET_KEY=minioadmin
   MINIO_BUCKET_PREFIX=pattern-stack
   MINIO_SECURE=false

   # Storage Behavior
   STORAGE_DEFAULT_BUCKET=default
   STORAGE_URL_EXPIRY=3600
   ```

**Acceptance Criteria**:
- ✅ All settings documented
- ✅ Sensible defaults
- ✅ .env.example updated
- ✅ Settings grouped logically

### Phase 5: Testing

**Why**: Ensure factory and routing work correctly with comprehensive test coverage.

**Files**:
- `pattern_stack/__tests__/atoms/storage/test_factory.py` (create)
- `pattern_stack/__tests__/atoms/storage/test_routing.py` (create)

**Tasks**:

1. **Test Factory Function**
   ```python
   """Tests for storage factory pattern."""

   import pytest
   from unittest.mock import patch, MagicMock

   from pattern_stack.atoms.storage import get_storage, reset_storage
   from pattern_stack.atoms.storage.base import StorageBase


   class TestStorageFactory:
       """Test storage factory singleton pattern."""

       def teardown_method(self):
           """Reset storage after each test."""
           reset_storage()

       def test_get_storage_returns_singleton(self):
           """Test that get_storage returns the same instance."""
           storage1 = get_storage()
           storage2 = get_storage()
           assert storage1 is storage2

       def test_get_storage_default_backend(self):
           """Test default backend is local storage."""
           storage = get_storage()
           assert isinstance(storage, StorageBase)
           # Check it's LocalStorage
           assert storage.__class__.__name__ == "LocalStorage"

       @patch("pattern_stack.atoms.storage.factory.get_settings")
       def test_get_storage_minio_backend(self, mock_settings):
           """Test MinIO backend selection."""
           mock_settings.return_value = MagicMock(
               STORAGE_BACKEND="minio",
               MINIO_ENDPOINT="localhost:9000",
               MINIO_ACCESS_KEY="test",
               MINIO_SECRET_KEY="test",
               MINIO_BUCKET_PREFIX="test",
               MINIO_SECURE=False,
               STORAGE_DEFAULT_BUCKET="default",
               STORAGE_URL_EXPIRY=3600,
           )

           storage = get_storage()
           assert storage.__class__.__name__ == "MinIOStorage"

       @patch("pattern_stack.atoms.storage.factory.get_settings")
       def test_get_storage_missing_minio_config(self, mock_settings):
           """Test error when MinIO backend lacks configuration."""
           mock_settings.return_value = MagicMock(
               STORAGE_BACKEND="minio",
               MINIO_ENDPOINT=None,
           )

           with pytest.raises(RuntimeError, match="MINIO_ENDPOINT not configured"):
               get_storage()

       @patch("pattern_stack.atoms.storage.factory.get_settings")
       def test_get_storage_unknown_backend(self, mock_settings):
           """Test error for unknown backend."""
           mock_settings.return_value = MagicMock(STORAGE_BACKEND="unknown")

           with pytest.raises(ValueError, match="Unknown storage backend"):
               get_storage()

       def test_reset_storage_clears_singleton(self):
           """Test reset_storage clears the singleton."""
           storage1 = get_storage()
           reset_storage()
           storage2 = get_storage()
           assert storage1 is not storage2
   ```

2. **Test Bucket Routing**
   ```python
   """Tests for storage bucket routing."""

   import pytest
   from pattern_stack.atoms.storage.routing import (
       get_bucket_for_activity,
       get_bucket_for_extension,
       get_bucket_for_content_type,
       get_temp_bucket,
       get_transcript_bucket,
       generate_storage_path,
   )


   class TestBucketRouting:
       """Test bucket routing logic."""

       def test_get_bucket_for_activity_voice(self):
           """Test voice activity routing."""
           assert get_bucket_for_activity("voice") == "activities/voice"

       def test_get_bucket_for_activity_file(self):
           """Test file activity routing."""
           assert get_bucket_for_activity("file") == "activities/files"

       def test_get_bucket_for_activity_unknown(self):
           """Test unknown activity defaults correctly."""
           assert get_bucket_for_activity("unknown") == "activities/default"

       @pytest.mark.parametrize("filename,expected", [
           ("recording.wav", "activities/voice"),
           ("audio.mp3", "activities/voice"),
           ("document.pdf", "activities/files"),
           ("notes.txt", "activities/files"),
           ("photo.jpg", "media/images"),
           ("video.mp4", "media/videos"),
           ("unknown.xyz", "default"),
       ])
       def test_get_bucket_for_extension(self, filename, expected):
           """Test file extension routing."""
           assert get_bucket_for_extension(filename) == expected

       @pytest.mark.parametrize("content_type,expected", [
           ("audio/wav", "activities/voice"),
           ("audio/mpeg", "activities/voice"),
           ("application/pdf", "activities/files"),
           ("text/plain", "activities/files"),
           ("image/jpeg", "media/images"),
           ("video/mp4", "media/videos"),
           ("application/octet-stream", "default"),
       ])
       def test_get_bucket_for_content_type(self, content_type, expected):
           """Test MIME type routing."""
           assert get_bucket_for_content_type(content_type) == expected

       def test_get_temp_bucket(self):
           """Test temp bucket constant."""
           assert get_temp_bucket() == "temp"

       def test_get_transcript_bucket(self):
           """Test transcript bucket constant."""
           assert get_transcript_bucket() == "transcripts"


   class TestPathGeneration:
       """Test storage path generation."""

       def test_generate_path_auto_bucket(self):
           """Test automatic bucket detection."""
           bucket, path = generate_storage_path("recording.wav")
           assert bucket == "activities/voice"
           assert path.endswith(".wav")

       def test_generate_path_with_date(self):
           """Test date folder generation."""
           bucket, path = generate_storage_path("file.pdf", add_date=True)
           assert "/" in path  # Contains date folder
           import re
           assert re.search(r"\d{4}-\d{2}-\d{2}", path)  # YYYY-MM-DD

       def test_generate_path_preserve_name(self):
           """Test preserving original filename."""
           bucket, path = generate_storage_path("important.pdf", preserve_name=True)
           assert path.endswith("important.pdf")

       def test_generate_path_uuid_name(self):
           """Test UUID-based naming."""
           bucket, path = generate_storage_path("file.pdf", preserve_name=False)
           assert "file.pdf" not in path
           assert path.endswith(".pdf")

       def test_generate_path_with_prefix(self):
           """Test path prefix."""
           bucket, path = generate_storage_path("file.pdf", prefix="user-123", add_date=False)
           assert path.startswith("user-123/")
   ```

**Acceptance Criteria**:
- ✅ Factory tests: singleton, backend selection, error cases
- ✅ Routing tests: all mapping functions, edge cases
- ✅ Path generation tests: UUID, preserve name, date folders
- ✅ 80%+ code coverage
- ✅ All tests pass

### Phase 6: Documentation

**Why**: Document the factory and routing API for developers.

**Files**:
- `pattern_stack/atoms/storage/README.md` (create)
- `pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` (update)

**Tasks**:

1. **Create Storage README**
   ```markdown
   # Storage Subsystem

   Factory pattern and bucket routing for file storage.

   ## Quick Start

   ```python
   from pattern_stack.atoms.storage import get_storage, generate_storage_path

   # Get singleton instance
   storage = get_storage()

   # Auto-route file to appropriate bucket
   bucket, path = generate_storage_path("recording.wav")
   url = await storage.upload(file, path, bucket=bucket)
   ```

   ## Factory Pattern

   ### get_storage()
   Returns configured singleton instance based on `STORAGE_BACKEND` setting.

   ### reset_storage()
   Clears singleton for testing.

   ## Bucket Routing

   Files are automatically routed to buckets based on type:
   - Voice files (`.wav`, `.mp3`) → `activities/voice`
   - Documents (`.pdf`, `.docx`) → `activities/files`
   - Images → `media/images`
   - Videos → `media/videos`

   ## Configuration

   ```bash
   STORAGE_BACKEND=local  # local, minio, s3
   STORAGE_LOCAL_PATH=./storage
   ```

   See `INFRASTRUCTURE-SUBSYSTEMS.md` for complete documentation.
   ```

2. **Update Infrastructure Subsystems Doc**
   - Add Storage Subsystem section after Cache
   - Document factory pattern
   - Document bucket routing strategy
   - Add usage examples

**Acceptance Criteria**:
- ✅ README.md created
- ✅ INFRASTRUCTURE-SUBSYSTEMS.md updated
- ✅ Examples included
- ✅ Configuration documented

## Testing Strategy

### Unit Tests
- Factory singleton behavior
- Backend selection logic
- Bucket routing functions
- Path generation utilities
- Error handling (missing config, unknown backend)

### Integration Tests
- Factory with real backends (LocalStorage, MinIOStorage)
- End-to-end upload with routing
- Settings integration

### Test Coverage
- Target: 80%+ (framework minimum)
- Critical paths: 100% (factory, routing)
- Error paths: 100%

### Test Files
```
pattern_stack/__tests__/atoms/storage/
├── test_factory.py              # Factory pattern tests
├── test_routing.py              # Bucket routing tests
└── test_integration.py          # End-to-end tests (optional)
```

## Success Metrics

### Code Quality
- ✅ mypy --strict passes
- ✅ ruff linting passes
- ✅ 80%+ test coverage
- ✅ All tests pass

### Functionality
- ✅ get_storage() returns singleton
- ✅ Backend selection via settings
- ✅ Bucket routing works for all file types
- ✅ Path generation includes date folders
- ✅ UUID-based filenames (default)
- ✅ Error messages are clear

### Architecture
- ✅ Follows cache/events factory pattern exactly
- ✅ Zero imports from features/molecules/organisms
- ✅ Type-safe API
- ✅ Clean public exports

## Related Issues

- **BE-154**: Epic: Storage Infrastructure Subsystem (parent)
- **BE-157**: StorageBase Protocol & Local Backend (dependency)
- **BE-159**: MinIO Backend Implementation (blocked by this)
- **DEAL-60**: ActivityProcessing Workflow (consumer)

## References

### Codebase
- `/home/user/backend-patterns/pattern_stack/atoms/cache/factory.py` - Factory pattern reference
- `/home/user/backend-patterns/pattern_stack/atoms/shared/events/factory.py` - Factory with error handling
- `/home/user/backend-patterns/pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md` - Subsystem pattern docs

### Documentation
- Infrastructure Subsystems Pattern
- Atomic Architecture v2.1
- Field Abstraction Guide

---

**Generated**: 2025-11-15
**Status**: Ready for Implementation
**Estimated Effort**: 4-6 hours
