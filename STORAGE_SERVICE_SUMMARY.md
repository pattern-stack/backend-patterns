# Pattern Stack Storage Subsystem - Implementation Summary

## Overview

The Pattern Stack Storage Subsystem is an **Infrastructure Subsystem** (atoms layer) that provides a clean, swappable abstraction for file storage operations. Currently implemented with S3/MinIO backend support.

**Location**: `pattern_stack/atoms/storage/`

## Architecture

### Core Components

```
pattern_stack/atoms/storage/
├── base.py              # StorageBase abstract class (interface contract)
├── backends/
│   └── s3.py           # S3Storage implementation (AWS S3 + MinIO)
├── schemas.py          # Pydantic models (UploadResult, FileMetadata)
└── exceptions.py       # Custom exception hierarchy
```

### Class Hierarchy

```python
StorageBase (ABC)
    ├── upload()      # Upload file with metadata
    ├── download()    # Retrieve file as bytes
    └── delete()      # Remove file from storage

S3Storage(StorageBase)
    # Implements all abstract methods with S3/MinIO backend
```

## Key Features

### 1. **Async Context Manager Pattern**
```python
async with S3Storage() as storage:
    result = await storage.upload(bucket, key, content)
    # Resources automatically cleaned up
```

### 2. **Multi-Cloud Support**
- **AWS S3**: Production cloud storage
- **MinIO**: Local development, self-hosted deployments
- Switchable via `endpoint_url` parameter

### 3. **Robust Error Handling**
Six specialized exception types:
- `StorageError` - Base exception
- `BucketNotFoundError` - Bucket doesn't exist
- `ObjectNotFoundError` - File not found
- `UploadError` - Upload failed
- `DownloadError` - Download failed
- `ConnectionError` - Network/connection issues

### 4. **Retry Logic with Exponential Backoff**
- 3 automatic retry attempts
- Delays: 1s → 2s → 4s
- Handles transient network failures
- Configurable via `_retry_with_backoff()` method

### 5. **Content-Type Detection**
- Automatic MIME type detection from filename
- Uses Python's `mimetypes` module
- Falls back to `application/octet-stream`

### 6. **Metadata Support**
- Attach custom key-value metadata to files
- Preserved during storage operations
- Accessible in upload results

### 7. **Bucket Validation**
- Pre-flight bucket existence check
- Prevents failed uploads to non-existent buckets
- Clear error messages

## Configuration

### Settings (`pattern_stack/atoms/config/settings.py`)

```python
# Environment variables or .env file
STORAGE_ENDPOINT: str | None = None           # e.g., "http://localhost:9000" for MinIO
STORAGE_ACCESS_KEY: str | None = None         # S3/MinIO access key
STORAGE_SECRET_KEY: str | None = None         # S3/MinIO secret key
STORAGE_REGION: str = "us-east-1"            # AWS region
STORAGE_USE_SSL: bool = True                 # SSL for connections
```

### Docker Compose (MinIO for Development)

```yaml
minio:
  image: minio/minio:latest
  ports:
    - "9000:9000"  # API
    - "9001:9001"  # Console
  environment:
    MINIO_ROOT_USER: minioadmin
    MINIO_ROOT_PASSWORD: minioadmin
  command: server /data --console-address ":9001"
```

## Usage Patterns

### Basic Upload/Download/Delete

```python
from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import StorageError

async def handle_file(file_content: bytes, filename: str):
    """Upload, download, and manage files."""

    async with S3Storage() as storage:
        try:
            # Upload
            result = await storage.upload(
                bucket="my-bucket",
                key=f"uploads/{filename}",
                content=file_content,
                filename=filename,
                metadata={
                    "user_id": "123",
                    "upload_date": "2025-11-17"
                }
            )

            # Returns UploadResult:
            # - bucket: str
            # - key: str
            # - url: str
            # - size: int
            # - content_type: str
            # - metadata: dict[str, str]

            # Download
            downloaded = await storage.download(
                bucket="my-bucket",
                key=f"uploads/{filename}"
            )
            # Returns: bytes

            # Delete
            success = await storage.delete(
                bucket="my-bucket",
                key=f"uploads/{filename}"
            )
            # Returns: bool

        except StorageError as e:
            # Handle storage-specific errors
            logger.error(f"Storage error: {e}")
            raise
```

### FastAPI Integration

```python
from fastapi import FastAPI, File, UploadFile, HTTPException
from pattern_stack.atoms.storage.backends.s3 import S3Storage

app = FastAPI()

@app.post("/files/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a file to object storage."""
    content = await file.read()

    async with S3Storage() as storage:
        result = await storage.upload(
            bucket="app-files",
            key=f"uploads/{file.filename}",
            content=content,
            filename=file.filename
        )

    return {
        "url": result.url,
        "size": result.size,
        "content_type": result.content_type
    }

@app.get("/files/download/{key:path}")
async def download_file(key: str):
    """Download a file from object storage."""
    async with S3Storage() as storage:
        content = await storage.download("app-files", key)

    return StreamingResponse(
        io.BytesIO(content),
        media_type="application/octet-stream"
    )
```

### Service Layer Pattern (Atomic Architecture)

```python
# features/files/repository.py
from pattern_stack.atoms.storage.backends.s3 import S3Storage

class FileRepository:
    """Repository for file storage operations."""

    def __init__(self, bucket: str = "app-files"):
        self.bucket = bucket
        self.storage = S3Storage()

    async def __aenter__(self):
        await self.storage.__aenter__()
        return self

    async def __aexit__(self, *args):
        await self.storage.__aexit__(*args)

    async def save_file(
        self,
        key: str,
        content: bytes,
        filename: str | None = None,
        metadata: dict[str, str] | None = None
    ) -> UploadResult:
        """Save file to storage."""
        return await self.storage.upload(
            bucket=self.bucket,
            key=key,
            content=content,
            filename=filename,
            metadata=metadata
        )

    async def get_file(self, key: str) -> bytes:
        """Retrieve file from storage."""
        return await self.storage.download(self.bucket, key)

    async def remove_file(self, key: str) -> bool:
        """Delete file from storage."""
        return await self.storage.delete(self.bucket, key)


# features/files/service.py
class FileService:
    """Service for file management business logic."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.repository = FileRepository()

    async def upload_user_file(
        self,
        user_id: int,
        filename: str,
        content: bytes
    ) -> dict:
        """Upload file and track in database."""
        # Generate unique key
        key = f"users/{user_id}/{uuid4()}/{filename}"

        # Store file
        async with self.repository as repo:
            result = await repo.save_file(
                key=key,
                content=content,
                filename=filename,
                metadata={"user_id": str(user_id)}
            )

        # Save metadata to database
        file_record = FileModel(
            user_id=user_id,
            filename=filename,
            storage_key=result.key,
            size=result.size,
            content_type=result.content_type,
            url=result.url
        )
        self.db.add(file_record)
        await self.db.commit()

        return {
            "id": file_record.id,
            "url": result.url,
            "size": result.size
        }
```

## Implementation in Sales-Patterns

### 1. **Install Dependencies** (Already in Pattern Stack)
```toml
# pyproject.toml
dependencies = [
    "aioboto3>=13.0.0",
    "types-aioboto3[s3]>=13.0.0",
]
```

### 2. **Configure Environment**
```bash
# .env
STORAGE_ENDPOINT=http://localhost:9000      # MinIO for dev
STORAGE_ACCESS_KEY=minioadmin
STORAGE_SECRET_KEY=minioadmin
STORAGE_REGION=us-east-1
STORAGE_USE_SSL=false                       # true for production AWS S3
```

### 3. **Create File Feature Layer**
```
sales_patterns/
├── features/
│   └── files/
│       ├── models.py        # File metadata DB model
│       ├── schemas/         # Pydantic schemas
│       ├── repository.py    # FileRepository (wraps S3Storage)
│       └── service.py       # FileService (business logic)
```

### 4. **Create File Organism (API)**
```
sales_patterns/
├── organisms/
│   └── api/
│       └── routers/
│           └── files.py     # FastAPI endpoints
```

### 5. **Implement Features**
- User file uploads (documents, images)
- File downloads with access control
- File deletion with cascade rules
- File listings and search
- File metadata tracking
- Quota management
- File sharing between users

## S3Storage Implementation Details

### Class: `S3Storage` (`pattern_stack/atoms/storage/backends/s3.py:30`)

**Initialization Parameters:**
```python
S3Storage(
    endpoint_url: str | None = None,      # Custom endpoint (MinIO)
    access_key: str | None = None,        # AWS access key
    secret_key: str | None = None,        # AWS secret key
    region: str | None = None,            # AWS region
    use_ssl: bool | None = None           # SSL toggle
)
# All parameters fall back to settings if None
```

**Key Methods:**

1. **`upload(bucket, key, content, filename=None, metadata=None)`**
   - Validates bucket exists
   - Detects content type
   - Uploads with retry logic
   - Returns `UploadResult` with URL, size, metadata

2. **`download(bucket, key)`**
   - Retrieves object from S3
   - Returns raw bytes
   - Handles streaming body
   - Raises `ObjectNotFoundError` if missing

3. **`delete(bucket, key)`**
   - Deletes object (idempotent)
   - Returns `True` on success
   - S3 returns success even if object doesn't exist

**Internal Helpers:**
- `_validate_bucket()` - Checks bucket existence
- `_detect_content_type()` - MIME type detection
- `_retry_with_backoff()` - Exponential backoff retry logic

## Testing

### Unit Tests (`pattern_stack/__tests__/atoms/storage/test_s3_backend.py`)
- 21 comprehensive tests
- 89% coverage on S3Storage
- Mocked aioboto3 client
- Tests all operations, error cases, retry logic

### Integration Testing
```bash
# Start MinIO
make services-up

# Run tests
make test-integration

# Manual testing
python test_storage_upload.py
```

## Production Deployment

### AWS S3 Configuration
```python
# Production settings
STORAGE_ENDPOINT=None                          # Uses AWS S3
STORAGE_ACCESS_KEY=<aws-access-key>
STORAGE_SECRET_KEY=<aws-secret-key>
STORAGE_REGION=us-east-1
STORAGE_USE_SSL=True
```

### Best Practices
1. **Bucket Organization**: Use prefixed keys for organization
   - `users/{user_id}/documents/`
   - `users/{user_id}/images/`
   - `shared/templates/`

2. **Security**: Implement access control in service layer
   - Verify user owns file before download
   - Check permissions before delete
   - Don't expose storage URLs directly

3. **Metadata Tracking**: Store file metadata in database
   - File ID, user ID, filename
   - Storage bucket/key
   - Upload date, size, content type
   - Access tracking, sharing status

4. **Error Handling**: Use specific exception types
   - `BucketNotFoundError` → 500 Internal Error
   - `ObjectNotFoundError` → 404 Not Found
   - `UploadError` → 500 Storage Error
   - `ConnectionError` → 503 Service Unavailable

5. **Resource Management**: Always use context manager
   ```python
   async with S3Storage() as storage:
       # Operations here
   # Connections automatically closed
   ```

## Example: Complete File Management Feature

### Database Model
```python
class FileModel(BasePattern):
    __tablename__ = "files"

    filename = Field(str, required=True, max_length=255)
    storage_key = Field(str, required=True, unique=True, max_length=512)
    size = Field(int, required=True, min=0)
    content_type = Field(str, required=True, max_length=127)
    url = Field(str, required=True, max_length=1024)

    # Relations
    user_id = Field(UUID, foreign_key="users.id", required=True, index=True)
```

### API Endpoint
```python
@router.post("/files/upload")
async def upload_file(
    file: UploadFile = File(...),
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Upload a file."""
    service = FileService(db)
    result = await service.upload_user_file(
        user_id=user_id,
        filename=file.filename,
        content=await file.read()
    )
    return result
```

## Summary

**What We Built:**
- ✅ Abstract storage interface (`StorageBase`)
- ✅ S3/MinIO implementation (`S3Storage`)
- ✅ Robust error handling (6 exception types)
- ✅ Retry logic with exponential backoff
- ✅ Content-type detection
- ✅ Metadata support
- ✅ Comprehensive test suite (21 tests, 89% coverage)

**How to Use in Sales-Patterns:**
1. Import `S3Storage` from atoms
2. Create file repository wrapping storage operations
3. Build service layer with business logic
4. Expose via FastAPI endpoints
5. Track file metadata in database
6. Implement access control in service layer

**Key Benefits:**
- 🔄 Swappable backends (S3, MinIO, future: GCS, Azure)
- 🛡️ Type-safe with Pydantic schemas
- ♻️ Automatic retry for transient failures
- 🧪 Fully tested and production-ready
- 📦 Clean separation of concerns (Atomic Architecture)
