"""Unit tests for file listing operations."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ListFilesError,
    StorageError,
)
from pattern_stack.atoms.storage.schemas import FileMetadata

pytestmark = pytest.mark.unit


@pytest.fixture
def s3_storage():
    """Create S3Storage instance for testing."""
    return S3Storage(
        endpoint_url="http://localhost:9000",
        access_key="test-access-key",
        secret_key="test-secret-key",
        region="us-east-1",
        use_ssl=False,
    )


@pytest.fixture
def mock_list_response():
    """Mock list_objects_v2 response with multiple files."""
    return {
        "Contents": [
            {
                "Key": "file1.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": '"abc123"',
                "ContentType": "text/plain",
            },
            {
                "Key": "file2.pdf",
                "Size": 2048,
                "LastModified": datetime(2024, 1, 2, 12, 0, 0, tzinfo=UTC),
                "ETag": '"def456"',
                "ContentType": "application/pdf",
            },
            {
                "Key": "file3.jpg",
                "Size": 4096,
                "LastModified": datetime(2024, 1, 3, 12, 0, 0, tzinfo=UTC),
                "ETag": '"ghi789"',
                "ContentType": "image/jpeg",
            },
        ],
        "IsTruncated": False,
    }


@pytest.fixture
def mock_s3_client():
    """Mock aioboto3 S3 client."""
    client = AsyncMock()
    client.exceptions = MagicMock()
    client.exceptions.NoSuchBucket = type("NoSuchBucket", (Exception,), {})
    return client


@pytest.mark.asyncio
async def test_list_files_basic(s3_storage, mock_s3_client, mock_list_response):
    """Test basic file listing."""
    s3_storage._client = mock_s3_client
    mock_s3_client.list_objects_v2 = AsyncMock(return_value=mock_list_response)

    files = await s3_storage.list_files("test-bucket")

    assert len(files) == 3
    assert all(isinstance(f, FileMetadata) for f in files)

    # Check first file
    assert files[0].key == "file1.txt"
    assert files[0].size == 1024
    assert files[0].content_type == "text/plain"
    assert files[0].etag == "abc123"

    # Verify client was called correctly
    mock_s3_client.list_objects_v2.assert_called_once()
    call_args = mock_s3_client.list_objects_v2.call_args
    assert call_args.kwargs["Bucket"] == "test-bucket"
    assert call_args.kwargs["Prefix"] == ""


@pytest.mark.asyncio
async def test_list_files_empty_bucket(s3_storage, mock_s3_client):
    """Test listing empty bucket returns empty list."""
    s3_storage._client = mock_s3_client
    mock_s3_client.list_objects_v2 = AsyncMock(
        return_value={"IsTruncated": False}  # No Contents key
    )

    files = await s3_storage.list_files("empty-bucket")

    assert files == []
    assert isinstance(files, list)


@pytest.mark.asyncio
async def test_list_files_with_prefix(s3_storage, mock_s3_client, mock_list_response):
    """Test prefix filtering."""
    s3_storage._client = mock_s3_client
    mock_s3_client.list_objects_v2 = AsyncMock(return_value=mock_list_response)

    files = await s3_storage.list_files("test-bucket", prefix="uploads/2024/")

    assert len(files) == 3

    # Verify prefix was passed correctly
    call_args = mock_s3_client.list_objects_v2.call_args
    assert call_args.kwargs["Prefix"] == "uploads/2024/"


@pytest.mark.asyncio
async def test_list_files_pagination(s3_storage, mock_s3_client):
    """Test pagination with multiple pages."""
    s3_storage._client = mock_s3_client

    # First page
    first_page = {
        "Contents": [
            {
                "Key": f"file{i}.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": f'"etag{i}"',
            }
            for i in range(1000)
        ],
        "IsTruncated": True,
        "NextContinuationToken": "token123",
    }

    # Second page
    second_page = {
        "Contents": [
            {
                "Key": f"file{i}.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": f'"etag{i}"',
            }
            for i in range(1000, 1500)
        ],
        "IsTruncated": False,
    }

    mock_s3_client.list_objects_v2 = AsyncMock(side_effect=[first_page, second_page])

    files = await s3_storage.list_files("test-bucket")

    # Should have fetched both pages
    assert len(files) == 1500
    assert mock_s3_client.list_objects_v2.call_count == 2

    # Check that continuation token was used
    second_call_args = mock_s3_client.list_objects_v2.call_args_list[1]
    assert second_call_args.kwargs["ContinuationToken"] == "token123"


@pytest.mark.asyncio
async def test_list_files_max_results(s3_storage, mock_s3_client):
    """Test max_results limit."""
    s3_storage._client = mock_s3_client

    # Mock should return only 10 items when MaxKeys=10
    limited_response = {
        "Contents": [
            {
                "Key": f"file{i}.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": f'"etag{i}"',
            }
            for i in range(10)
        ],
        "IsTruncated": False,
    }

    mock_s3_client.list_objects_v2 = AsyncMock(return_value=limited_response)

    files = await s3_storage.list_files("test-bucket", max_results=10)

    # Should only return first 10 files
    assert len(files) == 10

    # Should have passed MaxKeys parameter
    call_args = mock_s3_client.list_objects_v2.call_args
    assert call_args.kwargs["MaxKeys"] == 10


@pytest.mark.asyncio
async def test_list_files_bucket_not_found(s3_storage, mock_s3_client):
    """Test error when bucket doesn't exist."""
    s3_storage._client = mock_s3_client
    mock_s3_client.list_objects_v2 = AsyncMock(
        side_effect=mock_s3_client.exceptions.NoSuchBucket()
    )

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage.list_files("nonexistent-bucket")

    assert "nonexistent-bucket" in str(exc_info.value)


@pytest.mark.asyncio
async def test_list_files_client_not_initialized(s3_storage):
    """Test error when client not initialized."""
    assert s3_storage._client is None

    with pytest.raises(StorageError) as exc_info:
        await s3_storage.list_files("test-bucket")

    assert "not initialized" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_list_files_generic_error(s3_storage, mock_s3_client):
    """Test error handling for generic exceptions."""
    s3_storage._client = mock_s3_client
    mock_s3_client.list_objects_v2 = AsyncMock(side_effect=Exception("Network error"))

    with pytest.raises(ListFilesError) as exc_info:
        await s3_storage.list_files("test-bucket")

    assert "Network error" in str(exc_info.value)


@pytest.mark.asyncio
async def test_list_files_paginated_iterator(s3_storage, mock_s3_client):
    """Test async iterator for pagination."""
    s3_storage._client = mock_s3_client

    # First page
    first_page = {
        "Contents": [
            {
                "Key": "file1.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": '"etag1"',
            },
            {
                "Key": "file2.txt",
                "Size": 2048,
                "LastModified": datetime(2024, 1, 2, 12, 0, 0, tzinfo=UTC),
                "ETag": '"etag2"',
            },
        ],
        "IsTruncated": True,
        "NextContinuationToken": "token123",
    }

    # Second page
    second_page = {
        "Contents": [
            {
                "Key": "file3.txt",
                "Size": 3072,
                "LastModified": datetime(2024, 1, 3, 12, 0, 0, tzinfo=UTC),
                "ETag": '"etag3"',
            },
        ],
        "IsTruncated": False,
    }

    mock_s3_client.list_objects_v2 = AsyncMock(side_effect=[first_page, second_page])

    # Collect all files from iterator
    files = []
    async for file in s3_storage.list_files_paginated("test-bucket"):
        files.append(file)

    assert len(files) == 3
    assert files[0].key == "file1.txt"
    assert files[1].key == "file2.txt"
    assert files[2].key == "file3.txt"

    # Should have made 2 API calls
    assert mock_s3_client.list_objects_v2.call_count == 2


@pytest.mark.asyncio
async def test_list_files_paginated_with_prefix(s3_storage, mock_s3_client):
    """Test paginated iterator with prefix."""
    s3_storage._client = mock_s3_client

    response = {
        "Contents": [
            {
                "Key": "uploads/file1.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": '"etag1"',
            },
        ],
        "IsTruncated": False,
    }

    mock_s3_client.list_objects_v2 = AsyncMock(return_value=response)

    files = []
    async for file in s3_storage.list_files_paginated("test-bucket", prefix="uploads/"):
        files.append(file)

    assert len(files) == 1
    assert files[0].key == "uploads/file1.txt"

    # Verify prefix was passed
    call_args = mock_s3_client.list_objects_v2.call_args
    assert call_args.kwargs["Prefix"] == "uploads/"


@pytest.mark.asyncio
async def test_list_files_paginated_page_size(s3_storage, mock_s3_client):
    """Test paginated iterator with custom page size."""
    s3_storage._client = mock_s3_client

    response = {
        "Contents": [
            {
                "Key": "file1.txt",
                "Size": 1024,
                "LastModified": datetime(2024, 1, 1, 12, 0, 0, tzinfo=UTC),
                "ETag": '"etag1"',
            },
        ],
        "IsTruncated": False,
    }

    mock_s3_client.list_objects_v2 = AsyncMock(return_value=response)

    files = []
    async for file in s3_storage.list_files_paginated("test-bucket", page_size=100):
        files.append(file)

    # Verify page size was passed
    call_args = mock_s3_client.list_objects_v2.call_args
    assert call_args.kwargs["MaxKeys"] == 100
