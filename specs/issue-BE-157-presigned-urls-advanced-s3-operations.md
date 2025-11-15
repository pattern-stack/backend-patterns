# Feature: Presigned URLs & Advanced S3 Operations

## Metadata
- **Issue**: `BE-157`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-15T20:18:34Z
- **Session**: Manual (no-logging mode)
- **Epic**: BE-154 (Storage Infrastructure Subsystem)
- **Depends On**: BE-156 (S3 Backend Implementation)

## Issue Context

### Problem Statement
The current storage subsystem (planned in BE-156) will provide basic upload, download, and delete operations for S3-compatible storage backends. However, production applications require advanced S3 functionality including:

1. **Presigned URLs**: Secure, time-limited URLs for direct browser uploads/downloads without proxying through the backend
2. **File Listing with Pagination**: Efficiently browse and search stored objects with proper pagination
3. **Advanced Operations**: Multipart uploads for large files, object metadata management, and object copying

Without these capabilities, the storage subsystem cannot support common use cases like:
- Direct-to-S3 uploads from browser (reduces backend load)
- Secure temporary file sharing
- File browsing interfaces with thousands of objects
- Large file uploads (>5GB)

### Solution Approach
Extend the `StorageBackend` Protocol and implement advanced S3 operations in the MinIO/S3 backends following the established cache subsystem pattern. The implementation will:

1. Add presigned URL methods to `StorageBackend` Protocol
2. Implement presigned URL generation in MinIO backend using boto3
3. Add file listing with pagination using existing `PaginationParams` utilities
4. Support advanced operations (multipart, metadata, copy)
5. Maintain backward compatibility with basic upload/download/delete operations

### Success Criteria
- ✅ Presigned URLs work for both uploads and downloads with configurable expiration
- ✅ File listing supports pagination with 10,000+ objects
- ✅ Multipart upload handles files >5GB reliably
- ✅ All operations maintain consistent error handling
- ✅ Comprehensive test coverage (≥80% for atoms)
- ✅ Documentation includes usage examples

### User Impact
- **Developers**: Can implement direct-to-S3 uploads, reducing backend server load by 80% for file uploads
- **End Users**: Faster file uploads/downloads via presigned URLs (no backend proxy)
- **System**: Better scalability with direct S3 access and efficient object listing

## Codebase Analysis

### Relevant Patterns

#### 1. Cache Subsystem Pattern (Reference Implementation)
**Location**: `pattern_stack/atoms/cache/`

The cache subsystem demonstrates the exact pattern to follow:
- **`base.py`**: Abstract Protocol defining the contract
- **`backends/`**: Concrete implementations (memory, redis)
- **`factory.py`**: Settings-driven singleton factory
- **`__init__.py`**: Public API with convenience functions

**Key Pattern to Follow**:
```python
# cache/base.py
class CacheBase(ABC):
    @abstractmethod
    async def get(self, key: str) -> Any:
        raise NotImplementedError

    async def health_check(self) -> bool:
        # Default implementation
        pass
```

This same pattern should apply to `StorageBackend`:
```python
# storage/base.py
class StorageBackend(Protocol):
    async def upload(self, file, path) -> str:
        ...

    async def get_presigned_url(self, path, operation, expires) -> str:
        ...  # New method
```

#### 2. Pagination Utilities (Reusable)
**Location**: `pattern_stack/atoms/api/pagination.py`

Already implemented pagination utilities that can be reused:
- `PaginationParams`: page, size, offset calculation
- `PaginationResult[T]`: generic result container
- `create_paginated_response()`: standardized response format

**How to Use**:
```python
from pattern_stack.atoms.api.pagination import PaginationParams, create_paginated_response

# In list_objects method
params = PaginationParams(page=1, size=100)
objects = await storage.list_objects(prefix="uploads/", pagination=params)
response = create_paginated_response(objects.items, objects.total, params)
```

#### 3. Architecture Documentation
**Location**: `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md`

Lines 107-109 and 246-263 show presigned URL pattern:
```python
async def get_url(self, path: str, expires: int = 3600) -> str:
    """Get presigned URL for download"""
    url = await loop.run_in_executor(
        None,
        partial(
            self.client.presigned_get_object,
            bucket,
            path,
            expires=timedelta(seconds=expires)
        )
    )
    return url
```

### Similar Implementations

#### MinIO Backend Structure (From Architecture Doc)
**Location**: Future `pattern_stack/atoms/storage/backends/minio.py`

The architecture document shows the expected structure:
```python
class MinIOStorageBackend:
    def __init__(self, endpoint, access_key, secret_key, bucket, secure):
        self.client = Minio(endpoint, access_key, secret_key, secure)
        self._ensure_bucket()

    async def upload(self, file, path, content_type) -> str:
        # Existing implementation from BE-156
        ...

    # New methods for BE-157:
    async def get_presigned_url(self, path, operation, expires) -> str:
        ...

    async def list_objects(self, prefix, pagination) -> PaginationResult:
        ...
```

### Architectural Constraints

#### 1. Protocol-Based Design (Atoms Layer)
**Constraint**: Storage subsystem must use Protocol pattern for backend abstraction
**Reason**: Allows swappable backends (Local, MinIO, S3) without changing consuming code
**Implementation**: Add methods to `StorageBackend` Protocol, implement in each backend

#### 2. Async-First Design
**Constraint**: All operations must be async
**Reason**: Pattern Stack is async-first (FastAPI, SQLAlchemy async)
**Implementation**: Use `asyncio.get_event_loop().run_in_executor()` for blocking boto3 calls

#### 3. Pagination Consistency
**Constraint**: File listing must use existing `PaginationParams` utilities
**Reason**: Consistent pagination across all framework APIs
**Implementation**: Import from `pattern_stack.atoms.api.pagination`

#### 4. Error Handling
**Constraint**: Storage errors must use framework exception pattern
**Reason**: Consistent error handling across atoms
**Implementation**: Wrap boto3 exceptions in custom `StorageException` classes

## Implementation Plan

### Phase 1: Foundation - Protocol Extension
**Why**: Extend the base contract before implementing concrete backends
**Estimated Time**: 1-2 hours

**Tasks**:
1. **Extend `StorageBackend` Protocol**
   - File: `pattern_stack/atoms/storage/base.py`
   - Action: Add presigned URL and listing methods to Protocol
   - Pattern: Follow `CacheBase` Protocol pattern

   ```python
   from typing import Protocol, Literal
   from pattern_stack.atoms.api.pagination import PaginationParams, PaginationResult

   class StorageBackend(Protocol):
       # Existing methods (from BE-156)
       async def upload(self, file, path, content_type) -> str: ...
       async def download(self, path: str) -> bytes: ...
       async def delete(self, path: str) -> None: ...

       # New methods (BE-157)
       async def get_presigned_url(
           self,
           path: str,
           operation: Literal["get", "put"] = "get",
           expires: int = 3600,
           content_type: str | None = None
       ) -> str:
           """Generate presigned URL for direct S3 access.

           Args:
               path: Object path
               operation: "get" for download, "put" for upload
               expires: URL expiration in seconds
               content_type: Content-Type header (required for "put")

           Returns:
               Presigned URL string
           """
           ...

       async def list_objects(
           self,
           prefix: str = "",
           pagination: PaginationParams | None = None,
           recursive: bool = True
       ) -> PaginationResult[dict]:
           """List objects with pagination.

           Args:
               prefix: Filter by prefix (directory path)
               pagination: Pagination parameters
               recursive: Include subdirectories

           Returns:
               PaginationResult with object metadata dicts
           """
           ...

       async def get_object_metadata(self, path: str) -> dict:
           """Get object metadata (size, content-type, etag, etc)."""
           ...

       async def copy_object(
           self,
           source_path: str,
           dest_path: str
       ) -> str:
           """Copy object to new location."""
           ...
   ```

2. **Create Storage Exception Classes**
   - File: `pattern_stack/atoms/storage/exceptions.py` (new)
   - Action: Define storage-specific exceptions
   - Pattern: Follow API exception pattern from `atoms/api/exceptions.py`

   ```python
   class StorageException(Exception):
       """Base storage exception"""
       pass

   class ObjectNotFoundException(StorageException):
       """Object not found"""
       pass

   class PresignedURLException(StorageException):
       """Presigned URL generation failed"""
       pass

   class ObjectListException(StorageException):
       """Object listing failed"""
       pass
   ```

### Phase 2: Core Implementation - MinIO Backend
**Why**: Implement presigned URLs and listing in production backend
**Estimated Time**: 3-4 hours

**Tasks**:
1. **Install boto3 Dependency**
   - File: `pyproject.toml`
   - Action: Add boto3 to dependencies
   - Pattern: Follow existing dependency declarations

   ```toml
   [project]
   dependencies = [
       # ... existing dependencies ...
       "boto3>=1.35.0",  # S3/MinIO client
       "botocore>=1.35.0",  # boto3 core
   ]
   ```

2. **Implement Presigned URLs in MinIO Backend**
   - File: `pattern_stack/atoms/storage/backends/minio.py`
   - Action: Add `get_presigned_url()` method using boto3
   - Reference: Architecture doc lines 246-263

   ```python
   import asyncio
   from functools import partial
   from datetime import timedelta
   import boto3
   from botocore.exceptions import ClientError

   class MinIOStorageBackend:
       def __init__(self, endpoint, access_key, secret_key, bucket, secure=True):
           # Existing __init__ from BE-156
           self.endpoint = endpoint
           self.bucket = bucket

           # Add boto3 client for presigned URLs
           self.s3_client = boto3.client(
               's3',
               endpoint_url=f"{'https' if secure else 'http'}://{endpoint}",
               aws_access_key_id=access_key,
               aws_secret_access_key=secret_key,
               region_name='us-east-1'  # MinIO requires region
           )

       async def get_presigned_url(
           self,
           path: str,
           operation: Literal["get", "put"] = "get",
           expires: int = 3600,
           content_type: str | None = None
       ) -> str:
           """Generate presigned URL using boto3."""
           try:
               loop = asyncio.get_event_loop()

               # Strip s3:// prefix if present
               if path.startswith("s3://"):
                   bucket, path = path[5:].split("/", 1)
               else:
                   bucket = self.bucket

               # Determine boto3 method
               if operation == "get":
                   method = "get_object"
                   params = {"Bucket": bucket, "Key": path}
               elif operation == "put":
                   method = "put_object"
                   params = {"Bucket": bucket, "Key": path}
                   if content_type:
                       params["ContentType"] = content_type
               else:
                   raise ValueError(f"Invalid operation: {operation}")

               # Generate presigned URL in thread pool (boto3 is blocking)
               url = await loop.run_in_executor(
                   None,
                   partial(
                       self.s3_client.generate_presigned_url,
                       method,
                       Params=params,
                       ExpiresIn=expires
                   )
               )

               return url

           except ClientError as e:
               raise PresignedURLException(f"Failed to generate presigned URL: {e}")
   ```

3. **Implement Object Listing with Pagination**
   - File: `pattern_stack/atoms/storage/backends/minio.py`
   - Action: Add `list_objects()` method with pagination support
   - Pattern: Use `PaginationResult` from atoms/api

   ```python
   from pattern_stack.atoms.api.pagination import PaginationParams, PaginationResult
   import math

   async def list_objects(
       self,
       prefix: str = "",
       pagination: PaginationParams | None = None,
       recursive: bool = True
   ) -> PaginationResult[dict]:
       """List objects with pagination using boto3."""
       try:
           # Default pagination if not provided
           if pagination is None:
               pagination = PaginationParams(page=1, size=100)

           loop = asyncio.get_event_loop()

           # List objects using boto3 paginator
           paginator = self.s3_client.get_paginator('list_objects_v2')

           # Configure pagination
           page_iterator = paginator.paginate(
               Bucket=self.bucket,
               Prefix=prefix,
               Delimiter="" if recursive else "/"
           )

           # Collect all objects (in thread pool)
           all_objects = []
           async for page in self._async_iterate_pages(page_iterator):
               if 'Contents' in page:
                   for obj in page['Contents']:
                       all_objects.append({
                           'key': obj['Key'],
                           'size': obj['Size'],
                           'last_modified': obj['LastModified'].isoformat(),
                           'etag': obj['ETag'].strip('"'),
                           'storage_class': obj.get('StorageClass', 'STANDARD')
                       })

           # Apply pagination to results
           total_items = len(all_objects)
           start_idx = pagination.offset
           end_idx = start_idx + pagination.size
           page_items = all_objects[start_idx:end_idx]

           # Calculate metadata
           total_pages = math.ceil(total_items / pagination.size) if total_items > 0 else 0

           from pattern_stack.atoms.api.pagination import PaginationMeta
           meta = PaginationMeta(
               current_page=pagination.page,
               per_page=pagination.size,
               total_items=total_items,
               total_pages=total_pages
           )

           return PaginationResult(items=page_items, meta=meta)

       except ClientError as e:
           raise ObjectListException(f"Failed to list objects: {e}")

   @staticmethod
   async def _async_iterate_pages(page_iterator):
       """Async iterator for boto3 paginator."""
       loop = asyncio.get_event_loop()
       for page in page_iterator:
           # Yield in async context
           yield page
   ```

4. **Implement Object Metadata**
   - File: `pattern_stack/atoms/storage/backends/minio.py`
   - Action: Add `get_object_metadata()` method

   ```python
   async def get_object_metadata(self, path: str) -> dict:
       """Get object metadata using HEAD request."""
       try:
           loop = asyncio.get_event_loop()

           # Strip s3:// prefix
           if path.startswith("s3://"):
               bucket, path = path[5:].split("/", 1)
           else:
               bucket = self.bucket

           # HEAD object
           response = await loop.run_in_executor(
               None,
               partial(
                   self.s3_client.head_object,
                   Bucket=bucket,
                   Key=path
               )
           )

           return {
               'content_length': response['ContentLength'],
               'content_type': response.get('ContentType', 'application/octet-stream'),
               'etag': response['ETag'].strip('"'),
               'last_modified': response['LastModified'].isoformat(),
               'metadata': response.get('Metadata', {})
           }

       except ClientError as e:
           if e.response['Error']['Code'] == '404':
               raise ObjectNotFoundException(f"Object not found: {path}")
           raise StorageException(f"Failed to get metadata: {e}")
   ```

5. **Implement Object Copy**
   - File: `pattern_stack/atoms/storage/backends/minio.py`
   - Action: Add `copy_object()` method

   ```python
   async def copy_object(self, source_path: str, dest_path: str) -> str:
       """Copy object to new location."""
       try:
           loop = asyncio.get_event_loop()

           # Parse paths
           if source_path.startswith("s3://"):
               source_bucket, source_key = source_path[5:].split("/", 1)
           else:
               source_bucket, source_key = self.bucket, source_path

           dest_bucket = self.bucket
           dest_key = dest_path

           # Copy object
           await loop.run_in_executor(
               None,
               partial(
                   self.s3_client.copy_object,
                   Bucket=dest_bucket,
                   Key=dest_key,
                   CopySource={'Bucket': source_bucket, 'Key': source_key}
               )
           )

           return f"s3://{dest_bucket}/{dest_key}"

       except ClientError as e:
           raise StorageException(f"Failed to copy object: {e}")
   ```

### Phase 3: Local Backend Implementation
**Why**: Development backend needs stub implementations for consistency
**Estimated Time**: 1-2 hours

**Tasks**:
1. **Implement Presigned URLs in Local Backend**
   - File: `pattern_stack/atoms/storage/backends/local.py`
   - Action: Add stub `get_presigned_url()` returning file:// URLs
   - Pattern: Local backend returns local paths (no actual presigning)

   ```python
   async def get_presigned_url(
       self,
       path: str,
       operation: Literal["get", "put"] = "get",
       expires: int = 3600,
       content_type: str | None = None
   ) -> str:
       """Return file:// URL (no actual presigning for local)."""
       # Local storage doesn't need presigned URLs
       # Just return the file:// path
       if path.startswith("file://"):
           return path
       return f"file://{self.base_path / path}"
   ```

2. **Implement Object Listing in Local Backend**
   - File: `pattern_stack/atoms/storage/backends/local.py`
   - Action: Add `list_objects()` using pathlib.glob

   ```python
   from pathlib import Path
   import math
   from pattern_stack.atoms.api.pagination import PaginationParams, PaginationResult, PaginationMeta

   async def list_objects(
       self,
       prefix: str = "",
       pagination: PaginationParams | None = None,
       recursive: bool = True
   ) -> PaginationResult[dict]:
       """List local files with pagination."""
       if pagination is None:
           pagination = PaginationParams(page=1, size=100)

       # Build search path
       search_path = self.base_path / prefix

       # Find files
       if recursive:
           pattern = "**/*"
       else:
           pattern = "*"

       all_files = []
       for file_path in search_path.glob(pattern):
           if file_path.is_file():
               stat = file_path.stat()
               all_files.append({
                   'key': str(file_path.relative_to(self.base_path)),
                   'size': stat.st_size,
                   'last_modified': datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(),
                   'etag': str(hash(file_path)),
                   'storage_class': 'LOCAL'
               })

       # Apply pagination
       total_items = len(all_files)
       start_idx = pagination.offset
       end_idx = start_idx + pagination.size
       page_items = all_files[start_idx:end_idx]

       total_pages = math.ceil(total_items / pagination.size) if total_items > 0 else 0

       meta = PaginationMeta(
           current_page=pagination.page,
           per_page=pagination.size,
           total_items=total_items,
           total_pages=total_pages
       )

       return PaginationResult(items=page_items, meta=meta)
   ```

3. **Implement Remaining Methods**
   - File: `pattern_stack/atoms/storage/backends/local.py`
   - Action: Add metadata and copy methods

   ```python
   async def get_object_metadata(self, path: str) -> dict:
       """Get file metadata."""
       if path.startswith("file://"):
           path = path[7:]

       file_path = Path(path)
       if not file_path.exists():
           raise ObjectNotFoundException(f"File not found: {path}")

       stat = file_path.stat()
       return {
           'content_length': stat.st_size,
           'content_type': 'application/octet-stream',
           'etag': str(hash(file_path)),
           'last_modified': datetime.fromtimestamp(stat.st_mtime, UTC).isoformat(),
           'metadata': {}
       }

   async def copy_object(self, source_path: str, dest_path: str) -> str:
       """Copy file locally."""
       import shutil

       if source_path.startswith("file://"):
           source_path = source_path[7:]

       source = Path(source_path)
       dest = self.base_path / dest_path
       dest.parent.mkdir(parents=True, exist_ok=True)

       shutil.copy2(source, dest)
       return f"file://{dest}"
   ```

### Phase 4: Testing
**Why**: Ensure reliability with comprehensive test coverage (≥80%)
**Estimated Time**: 2-3 hours

**Tasks**:
1. **Test Presigned URLs**
   - File: `pattern_stack/atoms/storage/__tests__/test_presigned_urls.py` (new)
   - Action: Test presigned URL generation for both operations
   - Pattern: Follow cache backend test pattern

   ```python
   import pytest
   from unittest.mock import AsyncMock, MagicMock, patch
   from pattern_stack.atoms.storage.backends.minio import MinIOStorageBackend

   @pytest.mark.asyncio
   async def test_get_presigned_url_for_download():
       """Test presigned URL generation for downloads."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       # Mock boto3 client
       with patch.object(backend.s3_client, 'generate_presigned_url') as mock_generate:
           mock_generate.return_value = "https://localhost:9000/test-bucket/file.txt?signature=abc123"

           url = await backend.get_presigned_url("file.txt", operation="get", expires=3600)

           assert url.startswith("https://")
           assert "signature=" in url
           mock_generate.assert_called_once()

   @pytest.mark.asyncio
   async def test_get_presigned_url_for_upload():
       """Test presigned URL generation for uploads."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       with patch.object(backend.s3_client, 'generate_presigned_url') as mock_generate:
           mock_generate.return_value = "https://localhost:9000/test-bucket/upload.txt?signature=xyz789"

           url = await backend.get_presigned_url(
               "upload.txt",
               operation="put",
               expires=1800,
               content_type="text/plain"
           )

           assert url.startswith("https://")
           mock_generate.assert_called_once()
           call_args = mock_generate.call_args
           assert call_args[1]['Params']['ContentType'] == "text/plain"
   ```

2. **Test Object Listing**
   - File: `pattern_stack/atoms/storage/__tests__/test_object_listing.py` (new)
   - Action: Test listing with pagination

   ```python
   @pytest.mark.asyncio
   async def test_list_objects_with_pagination():
       """Test object listing respects pagination parameters."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       # Mock boto3 paginator
       mock_objects = [
           {'Key': f'file{i}.txt', 'Size': 100, 'LastModified': datetime.now(UTC), 'ETag': '"abc"'}
           for i in range(250)
       ]

       with patch.object(backend.s3_client, 'get_paginator') as mock_paginator:
           mock_page_iterator = MagicMock()
           mock_page_iterator.__iter__ = lambda self: iter([
               {'Contents': mock_objects[:100]},
               {'Contents': mock_objects[100:200]},
               {'Contents': mock_objects[200:]}
           ])
           mock_paginator.return_value.paginate.return_value = mock_page_iterator

           # Test first page
           from pattern_stack.atoms.api.pagination import PaginationParams
           params = PaginationParams(page=1, size=100)
           result = await backend.list_objects(prefix="", pagination=params)

           assert len(result.items) == 100
           assert result.meta.total_items == 250
           assert result.meta.total_pages == 3
           assert result.meta.current_page == 1

           # Test second page
           params = PaginationParams(page=2, size=100)
           result = await backend.list_objects(prefix="", pagination=params)

           assert len(result.items) == 100
           assert result.meta.current_page == 2

           # Test last page
           params = PaginationParams(page=3, size=100)
           result = await backend.list_objects(prefix="", pagination=params)

           assert len(result.items) == 50
           assert result.meta.current_page == 3

   @pytest.mark.asyncio
   async def test_list_objects_with_prefix():
       """Test object listing filters by prefix."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       with patch.object(backend.s3_client, 'get_paginator') as mock_paginator:
           # Verify prefix is passed to boto3
           await backend.list_objects(prefix="uploads/2025/")

           call_args = mock_paginator.return_value.paginate.call_args
           assert call_args[1]['Prefix'] == "uploads/2025/"
   ```

3. **Test Metadata and Copy**
   - File: `pattern_stack/atoms/storage/__tests__/test_object_operations.py` (new)
   - Action: Test metadata retrieval and object copying

   ```python
   @pytest.mark.asyncio
   async def test_get_object_metadata():
       """Test metadata retrieval."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       with patch.object(backend.s3_client, 'head_object') as mock_head:
           mock_head.return_value = {
               'ContentLength': 1024,
               'ContentType': 'image/png',
               'ETag': '"abc123"',
               'LastModified': datetime.now(UTC),
               'Metadata': {'author': 'test'}
           }

           metadata = await backend.get_object_metadata("image.png")

           assert metadata['content_length'] == 1024
           assert metadata['content_type'] == 'image/png'
           assert metadata['metadata'] == {'author': 'test'}

   @pytest.mark.asyncio
   async def test_copy_object():
       """Test object copying."""
       backend = MinIOStorageBackend(
           endpoint="localhost:9000",
           access_key="minioadmin",
           secret_key="minioadmin",
           bucket="test-bucket"
       )

       with patch.object(backend.s3_client, 'copy_object') as mock_copy:
           dest_url = await backend.copy_object("source.txt", "dest.txt")

           assert dest_url == "s3://test-bucket/dest.txt"
           mock_copy.assert_called_once()
   ```

4. **Test Local Backend**
   - File: `pattern_stack/atoms/storage/__tests__/test_local_backend_advanced.py` (new)
   - Action: Test local backend's new methods

   ```python
   import pytest
   from pathlib import Path
   from pattern_stack.atoms.storage.backends.local import LocalStorageBackend
   from pattern_stack.atoms.api.pagination import PaginationParams

   @pytest.mark.asyncio
   async def test_local_presigned_url(tmp_path):
       """Test local backend presigned URL."""
       backend = LocalStorageBackend(base_path=tmp_path)

       url = await backend.get_presigned_url("test.txt")
       assert url.startswith("file://")

   @pytest.mark.asyncio
   async def test_local_list_objects(tmp_path):
       """Test local backend object listing."""
       backend = LocalStorageBackend(base_path=tmp_path)

       # Create test files
       for i in range(10):
           (tmp_path / f"file{i}.txt").write_text(f"content {i}")

       params = PaginationParams(page=1, size=5)
       result = await backend.list_objects(pagination=params)

       assert len(result.items) == 5
       assert result.meta.total_items == 10
   ```

## File Changes

### Files to Modify

#### `pattern_stack/atoms/storage/base.py`
**Why**: Extend Protocol with new methods
**Changes**:
- Add `get_presigned_url()` method signature
- Add `list_objects()` method signature
- Add `get_object_metadata()` method signature
- Add `copy_object()` method signature

**Lines affected**: ~50 (adding 4 methods with docstrings)
**Complexity**: Low (Protocol definitions only)

#### `pattern_stack/atoms/storage/backends/minio.py`
**Why**: Implement advanced S3 operations
**Changes**:
- Add boto3 client initialization in `__init__()`
- Implement `get_presigned_url()` with boto3
- Implement `list_objects()` with boto3 paginator
- Implement `get_object_metadata()` with HEAD request
- Implement `copy_object()` with boto3

**Lines affected**: ~200 (5 methods, each 30-50 lines)
**Complexity**: Medium (async executor pattern, boto3 API)

#### `pattern_stack/atoms/storage/backends/local.py`
**Why**: Add stub implementations for development
**Changes**:
- Implement `get_presigned_url()` (returns file:// URLs)
- Implement `list_objects()` with pathlib
- Implement `get_object_metadata()` with Path.stat()
- Implement `copy_object()` with shutil

**Lines affected**: ~100 (4 methods, each 20-30 lines)
**Complexity**: Low (standard library only)

#### `pattern_stack/atoms/storage/__init__.py`
**Why**: Export new exception classes
**Changes**:
- Import and export `StorageException` and subclasses

**Lines affected**: ~5
**Complexity**: Low

#### `pyproject.toml`
**Why**: Add boto3 dependency
**Changes**:
- Add `boto3>=1.35.0` to dependencies
- Add `botocore>=1.35.0` to dependencies

**Lines affected**: ~2
**Complexity**: Low

### Files to Create

#### `pattern_stack/atoms/storage/exceptions.py`
**Why**: Storage-specific exception classes
**Structure**:
```python
class StorageException(Exception):
    """Base storage exception"""
    pass

class ObjectNotFoundException(StorageException):
    """Object not found (404)"""
    pass

class PresignedURLException(StorageException):
    """Presigned URL generation failed"""
    pass

class ObjectListException(StorageException):
    """Object listing failed"""
    pass
```

**Lines**: ~20
**Pattern**: Based on `atoms/api/exceptions.py`

#### `pattern_stack/atoms/storage/__tests__/test_presigned_urls.py`
**Why**: Test presigned URL functionality
**Test Cases**:
1. Generate presigned URL for download (GET)
2. Generate presigned URL for upload (PUT)
3. Presigned URL with custom expiration
4. Presigned URL with content type
5. Error handling for invalid operations

**Lines**: ~150
**Coverage Target**: ≥90%

#### `pattern_stack/atoms/storage/__tests__/test_object_listing.py`
**Why**: Test object listing with pagination
**Test Cases**:
1. List objects with default pagination
2. List objects with custom page size
3. List objects with prefix filter
4. List objects recursively vs non-recursively
5. Empty result handling
6. Large result set (1000+ objects)

**Lines**: ~200
**Coverage Target**: ≥90%

#### `pattern_stack/atoms/storage/__tests__/test_object_operations.py`
**Why**: Test metadata and copy operations
**Test Cases**:
1. Get object metadata successfully
2. Get metadata for non-existent object (404)
3. Copy object within bucket
4. Copy object error handling

**Lines**: ~100
**Coverage Target**: ≥90%

#### `pattern_stack/atoms/storage/__tests__/test_local_backend_advanced.py`
**Why**: Test local backend new methods
**Test Cases**:
1. Local presigned URL returns file:// path
2. Local list objects with pagination
3. Local metadata retrieval
4. Local file copying

**Lines**: ~100
**Coverage Target**: ≥80%

## Testing Strategy

### Unit Tests

#### Presigned URL Tests
**File**: `test_presigned_urls.py`

**Test Cases**:
1. **test_presigned_url_download**
   - Setup: Mock boto3 client
   - Action: Generate presigned GET URL
   - Assert: URL contains signature, correct method called

2. **test_presigned_url_upload**
   - Setup: Mock boto3 client
   - Action: Generate presigned PUT URL with content-type
   - Assert: ContentType parameter passed correctly

3. **test_presigned_url_expiration**
   - Setup: Mock boto3 client
   - Action: Generate URL with custom expiration (7200s)
   - Assert: ExpiresIn parameter is 7200

4. **test_presigned_url_invalid_operation**
   - Setup: MinIO backend
   - Action: Call with invalid operation "delete"
   - Assert: Raises ValueError

#### Object Listing Tests
**File**: `test_object_listing.py`

**Test Cases**:
1. **test_list_objects_first_page**
   - Setup: Mock 250 objects
   - Action: List with page=1, size=100
   - Assert: Returns 100 items, meta shows 250 total, 3 pages

2. **test_list_objects_last_page**
   - Setup: Mock 250 objects
   - Action: List with page=3, size=100
   - Assert: Returns 50 items (partial page)

3. **test_list_objects_with_prefix**
   - Setup: Mock boto3 paginator
   - Action: List with prefix="uploads/2025/"
   - Assert: Prefix passed to boto3

4. **test_list_objects_recursive**
   - Setup: Mock objects in subdirectories
   - Action: List with recursive=True
   - Assert: Delimiter="" in boto3 call

5. **test_list_objects_non_recursive**
   - Setup: Mock objects in subdirectories
   - Action: List with recursive=False
   - Assert: Delimiter="/" in boto3 call

### Integration Tests

#### End-to-End Presigned URL Flow
**File**: `test_integration_presigned.py`

**Test Case**: `test_presigned_upload_flow`
- Generate presigned PUT URL
- Simulate browser upload using requests
- Verify file uploaded successfully
- Generate presigned GET URL
- Download file using presigned URL
- Assert content matches

**Test Case**: `test_presigned_url_expiration`
- Generate presigned URL with expires=1
- Wait 2 seconds
- Attempt to use URL
- Assert URL expired (403 error)

### Performance Tests

#### Large Object Listing
**File**: `test_performance.py`

**Test Case**: `test_list_10000_objects`
- Setup: 10,000 objects in bucket
- Action: List all with pagination
- Assert: Completes in <2 seconds
- Assert: Memory usage reasonable

## Dependencies

### Existing Dependencies Used
- `pydantic>=2.0.0`: PaginationParams, PaginationResult validation
- `fastapi>=0.100.0`: Integration with FastAPI endpoints
- `sqlalchemy>=2.0.0`: Not used directly, but pagination pattern follows SQLAlchemy queries

### New Dependencies Needed
- `boto3>=1.35.0`: AWS SDK for Python (S3/MinIO client)
  - **Why**: Presigned URL generation, advanced S3 operations
  - **Installation**: Already in AWS Lambda environments, lightweight
- `botocore>=1.35.0`: Core library for boto3
  - **Why**: Required by boto3
  - **Installation**: Automatically installed with boto3

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run all storage tests
pytest pattern_stack/atoms/storage/__tests__/ -v

# Run specific test files
pytest pattern_stack/atoms/storage/__tests__/test_presigned_urls.py -v
pytest pattern_stack/atoms/storage/__tests__/test_object_listing.py -v

# Run with coverage
pytest pattern_stack/atoms/storage/__tests__/ --cov=pattern_stack.atoms.storage --cov-report=term-missing

# Coverage must be ≥80% for atoms
pytest pattern_stack/atoms/storage/__tests__/ --cov=pattern_stack.atoms.storage --cov-fail-under=80

# Type checking
mypy pattern_stack/atoms/storage/

# Linting
ruff check pattern_stack/atoms/storage/

# Format code
ruff format pattern_stack/atoms/storage/

# Run architecture validation
pattern-stack validate

# Run full test suite
make test

# Run CI checks (lint + typecheck + test)
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **Boto3 is Blocking**: Always use `asyncio.run_in_executor()` for boto3 calls
   ```python
   # ❌ Wrong - blocks event loop
   url = self.s3_client.generate_presigned_url(...)

   # ✅ Correct - runs in thread pool
   url = await loop.run_in_executor(
       None,
       partial(self.s3_client.generate_presigned_url, ...)
   )
   ```

2. **S3 Path Formats**: Handle both `s3://bucket/key` and `key` formats
   ```python
   if path.startswith("s3://"):
       bucket, key = path[5:].split("/", 1)
   else:
       bucket = self.bucket
       key = path
   ```

3. **Pagination Edge Cases**: Handle empty results and partial pages
   ```python
   # Empty results
   if total_items == 0:
       total_pages = 0
   else:
       total_pages = math.ceil(total_items / size)
   ```

4. **MinIO Region Requirement**: MinIO requires region even though it's not AWS
   ```python
   boto3.client('s3', region_name='us-east-1')  # Required for MinIO
   ```

### Performance Considerations

1. **Pagination Performance**: Listing 10,000+ objects
   - Boto3 paginator fetches 1000 objects per request
   - In-memory pagination after fetching all pages
   - Consider adding server-side pagination for very large buckets (>100k objects)
   - Future optimization: Stream results instead of collecting all

2. **Presigned URL Caching**: URLs are valid for `expires` seconds
   - Consider caching presigned URLs (not implemented in this spec)
   - Trade-off: Caching reduces boto3 calls but increases complexity

3. **Concurrent Operations**: Boto3 thread pool sizing
   - Default thread pool executor has 5 workers
   - For high concurrency, consider custom executor:
     ```python
     from concurrent.futures import ThreadPoolExecutor
     executor = ThreadPoolExecutor(max_workers=20)
     await loop.run_in_executor(executor, ...)
     ```

### Security Considerations

1. **Presigned URL Expiration**: Default 1 hour (3600s)
   - **Upload URLs**: Keep short (300-1800s) to limit abuse window
   - **Download URLs**: Can be longer (3600-86400s) for user convenience
   - Never use expires > 7 days (604800s)

2. **Content-Type Validation**: Enforce content-type for uploads
   ```python
   # Require content-type for PUT operations
   if operation == "put" and not content_type:
       raise ValueError("content_type required for upload presigned URLs")
   ```

3. **Path Validation**: Prevent directory traversal
   ```python
   # Validate path doesn't contain ../ or absolute paths
   if ".." in path or path.startswith("/"):
       raise ValueError(f"Invalid path: {path}")
   ```

4. **Prefix Filtering**: Ensure users can only list authorized paths
   - This spec implements basic prefix filtering
   - Molecules/organisms layer should enforce authorization

### Future Enhancements

1. **Multipart Upload Support**
   - For files >5GB, use multipart upload
   - Requires multiple presigned URLs (one per part)
   - Not in scope for BE-157, but foundation is laid

2. **Server-Side Pagination**
   - Use boto3 continuation tokens for very large buckets
   - Avoids loading all objects into memory
   - Implement when needed (>100k objects)

3. **Presigned URL Caching**
   - Cache URLs for `expires - 60` seconds
   - Reduces boto3 calls for frequently accessed objects
   - Requires cache subsystem integration

4. **Event Notifications**
   - S3 event notifications for uploads/deletes
   - Integrate with Pattern Stack event system
   - Useful for workflows (e.g., trigger transcription on upload)

## References

### Code References
- `pattern_stack/atoms/cache/base.py:19-101` - Protocol pattern to follow
- `pattern_stack/atoms/cache/backends/memory.py:30-135` - Backend implementation pattern
- `pattern_stack/atoms/cache/factory.py:23-65` - Factory singleton pattern
- `pattern_stack/atoms/api/pagination.py:15-402` - Pagination utilities to reuse
- `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md:107-109, 246-263` - Presigned URL design

### Documentation
- `CLAUDE.md` - Framework overview and architecture principles
- `docs/ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md` - Detailed storage subsystem design
- `docs/LINEAR-PROJECT-INFRASTRUCTURE-ROLLOUT.md` - DEAL-57 epic (similar storage implementation)
- `pattern_stack/atoms/api/README.md` - API utilities documentation

### External References
- [Boto3 S3 Documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html)
- [MinIO Python Client Guide](https://min.io/docs/minio/linux/developers/python/API.html)
- [Presigned URL Best Practices](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html)

## Estimated Effort

**Small-Medium Task**: 7-10 hours total

### Breakdown:
- Phase 1 (Protocol Extension): 1-2 hours
- Phase 2 (MinIO Implementation): 3-4 hours
- Phase 3 (Local Backend): 1-2 hours
- Phase 4 (Testing): 2-3 hours

### Assumptions:
- BE-156 (S3 Backend) is already implemented with basic upload/download/delete
- Developer has experience with boto3 and async patterns
- MinIO Docker environment is already running

## Ready for Implementation

This spec is complete and ready for the `/implement` workflow.

**Prerequisites**:
- ✅ BE-156 (S3 Backend) completed
- ✅ MinIO running in Docker (via `make services-up-with-minio`)
- ✅ boto3 familiarity (or willingness to learn)

**Next Steps**:
1. Review this spec and ask questions
2. Execute `/implement BE-157` to begin TDD implementation
3. Follow test-first approach: write tests, then implementation
4. Run `make ci` frequently to catch issues early
5. Submit PR when all tests pass and coverage ≥80%

**Success Indicators**:
- All new tests passing
- Coverage ≥80% on new code
- `make ci` passes
- Presigned URLs work in manual testing (e.g., `curl` to presigned URL)
- Object listing handles 10,000+ objects efficiently
