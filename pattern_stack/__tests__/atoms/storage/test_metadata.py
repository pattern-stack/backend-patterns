"""Unit tests for metadata operations."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import MetadataError
from pattern_stack.atoms.storage.schemas import UploadResult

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
def mock_s3_client():
    """Mock aioboto3 S3 client."""
    client = AsyncMock()
    client.exceptions = MagicMock()
    client.exceptions.NoSuchBucket = type("NoSuchBucket", (Exception,), {})
    client.put_object = AsyncMock()
    return client


@pytest.mark.asyncio
async def test_upload_with_metadata(s3_storage, mock_s3_client):
    """Test upload with valid metadata."""
    s3_storage._client = mock_s3_client

    metadata = {"user": "123", "category": "documents", "version": "1.0"}

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test-file.txt",
        content=b"test content",
        filename="test-file.txt",
        metadata=metadata,
    )

    assert isinstance(result, UploadResult)
    assert result.metadata == metadata

    # Verify metadata was passed to put_object
    call_args = mock_s3_client.put_object.call_args
    assert call_args.kwargs["Metadata"] == metadata


@pytest.mark.asyncio
async def test_upload_without_metadata(s3_storage, mock_s3_client):
    """Test upload without metadata."""
    s3_storage._client = mock_s3_client

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test-file.txt",
        content=b"test content",
        filename="test-file.txt",
    )

    assert isinstance(result, UploadResult)
    assert result.metadata == {}

    # Verify no metadata was passed
    call_args = mock_s3_client.put_object.call_args
    assert "Metadata" not in call_args.kwargs


def test_validate_metadata_valid(s3_storage):
    """Test validation with valid metadata."""
    metadata = {
        "user-id": "12345",
        "category": "documents",
        "uploaded-by": "john.doe@example.com",
    }

    validated = s3_storage._validate_metadata(metadata)

    assert validated == metadata
    assert isinstance(validated, dict)


def test_validate_metadata_empty(s3_storage):
    """Test validation with empty metadata."""
    metadata = {}

    validated = s3_storage._validate_metadata(metadata)

    assert validated == {}


def test_validate_metadata_invalid_type(s3_storage):
    """Test validation fails with non-dict type."""
    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata("not a dict")  # type: ignore

    assert "must be a dictionary" in str(exc_info.value)


def test_validate_metadata_invalid_key(s3_storage):
    """Test validation fails with invalid key."""
    metadata = {"": "value"}  # Empty string key

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "Invalid metadata key" in str(exc_info.value)


def test_validate_metadata_invalid_key_type(s3_storage):
    """Test validation fails with non-string key."""
    metadata = {123: "value"}  # type: ignore

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "Invalid metadata key" in str(exc_info.value)


def test_validate_metadata_non_string_value(s3_storage):
    """Test validation fails with non-string value."""
    metadata = {"key": 123}  # type: ignore

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "must be string" in str(exc_info.value)


def test_validate_metadata_invalid_characters(s3_storage):
    """Test validation fails with invalid characters in key."""
    metadata = {"key\nwith\nnewlines": "value"}

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "Invalid characters" in str(exc_info.value)


def test_validate_metadata_too_large(s3_storage):
    """Test validation fails when metadata exceeds size limit."""
    # Create metadata that exceeds 2KB
    metadata = {f"key{i}": "x" * 100 for i in range(30)}

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "exceeds limit" in str(exc_info.value)


def test_validate_metadata_special_characters(s3_storage):
    """Test validation with allowed special characters."""
    metadata = {
        "content-type": "application/json",
        "user_id": "12345",
        "file.name": "document.pdf",
    }

    validated = s3_storage._validate_metadata(metadata)

    assert validated == metadata


def test_validate_metadata_unicode(s3_storage):
    """Test validation with Unicode characters in values."""
    metadata = {
        "description": "Document with émojis 🎉",
        "author": "José García",
    }

    validated = s3_storage._validate_metadata(metadata)

    assert validated == metadata


@pytest.mark.asyncio
async def test_upload_with_large_metadata_fails(s3_storage, mock_s3_client):
    """Test upload fails with metadata exceeding size limit."""
    s3_storage._client = mock_s3_client

    # Create oversized metadata
    metadata = {f"key{i}": "x" * 100 for i in range(30)}

    with pytest.raises(MetadataError) as exc_info:
        await s3_storage.upload(
            bucket="test-bucket",
            key="test-file.txt",
            content=b"test content",
            metadata=metadata,
        )

    assert "exceeds limit" in str(exc_info.value)


@pytest.mark.asyncio
async def test_upload_with_invalid_metadata_type(s3_storage, mock_s3_client):
    """Test upload fails with invalid metadata type."""
    s3_storage._client = mock_s3_client

    with pytest.raises(MetadataError) as exc_info:
        await s3_storage.upload(
            bucket="test-bucket",
            key="test-file.txt",
            content=b"test content",
            metadata="not a dict",  # type: ignore
        )

    assert "must be a dictionary" in str(exc_info.value)


def test_validate_metadata_carriage_return(s3_storage):
    """Test validation fails with carriage return in key."""
    metadata = {"key\rwith\rcarriage": "value"}

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "Invalid characters" in str(exc_info.value)


def test_validate_metadata_null_character(s3_storage):
    """Test validation fails with null character in key."""
    metadata = {"key\x00with\x00null": "value"}

    with pytest.raises(MetadataError) as exc_info:
        s3_storage._validate_metadata(metadata)

    assert "Invalid characters" in str(exc_info.value)
