"""Unit tests for S3 storage backend."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from botocore.exceptions import BotoCoreError, ClientError

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import (
    BucketNotFoundError,
    ConnectionError,
    DownloadError,
    ObjectNotFoundError,
    UploadError,
)
from pattern_stack.atoms.storage.schemas import UploadResult


@pytest.fixture
def mock_s3_client():
    """Mock S3 client for testing."""
    client = AsyncMock()
    # Default successful responses
    client.head_bucket = AsyncMock()
    client.put_object = AsyncMock()
    client.get_object = AsyncMock()
    client.delete_object = AsyncMock()
    return client


@pytest.fixture
def mock_aioboto3_session(mock_s3_client):
    """Mock aioboto3 Session."""
    session = MagicMock()
    client_context = AsyncMock()
    client_context.__aenter__ = AsyncMock(return_value=mock_s3_client)
    client_context.__aexit__ = AsyncMock()
    session.client.return_value = client_context
    return session


@pytest.fixture
async def s3_storage(mock_aioboto3_session):
    """Create S3Storage instance with mocked session."""
    with patch(
        "pattern_stack.atoms.storage.backends.s3.aioboto3.Session",
        return_value=mock_aioboto3_session,
    ):
        storage = S3Storage(
            endpoint_url="http://localhost:9000",
            access_key="minioadmin",
            secret_key="minioadmin",
        )
        async with storage:
            yield storage


# Initialization Tests


@pytest.mark.unit
def test_s3_storage_initialization():
    """Test S3Storage accepts configuration parameters."""
    storage = S3Storage(
        endpoint_url="http://localhost:9000",
        access_key="test-key",
        secret_key="test-secret",
        region="us-west-2",
        use_ssl=False,
    )

    assert storage._endpoint_url == "http://localhost:9000"
    assert storage._access_key == "test-key"
    assert storage._secret_key == "test-secret"
    assert storage._region == "us-west-2"
    assert storage._use_ssl is False


@pytest.mark.unit
@pytest.mark.asyncio
async def test_context_manager(mock_aioboto3_session):
    """Test async context manager creates and closes client."""
    with patch(
        "pattern_stack.atoms.storage.backends.s3.aioboto3.Session",
        return_value=mock_aioboto3_session,
    ):
        storage = S3Storage()

        assert storage._client is None

        async with storage:
            assert storage._client is not None
            mock_aioboto3_session.client.assert_called_once()


# Upload Tests


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_bytes(s3_storage, mock_s3_client):
    """Test upload with bytes content."""
    content = b"test file content"

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test-file.txt",
        content=content,
        filename="test-file.txt",
    )

    # Verify S3 client calls
    mock_s3_client.head_bucket.assert_called_once_with(Bucket="test-bucket")
    mock_s3_client.put_object.assert_called_once()
    call_args = mock_s3_client.put_object.call_args[1]
    assert call_args["Bucket"] == "test-bucket"
    assert call_args["Key"] == "test-file.txt"
    assert call_args["Body"] == content
    assert call_args["ContentType"] == "text/plain"

    # Verify result
    assert isinstance(result, UploadResult)
    assert result.bucket == "test-bucket"
    assert result.key == "test-file.txt"
    assert result.size == len(content)
    assert result.content_type == "text/plain"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_bucket_not_found(s3_storage, mock_s3_client):
    """Test upload raises BucketNotFoundError when bucket doesn't exist."""
    # Mock bucket validation failure
    error_response = {"Error": {"Code": "NoSuchBucket"}}
    mock_s3_client.head_bucket.side_effect = ClientError(error_response, "HeadBucket")

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage.upload(
            bucket="non-existent",
            key="test.txt",
            content=b"data",
        )

    assert exc_info.value.bucket == "non-existent"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_with_metadata(s3_storage, mock_s3_client):
    """Test upload includes metadata."""
    metadata = {"author": "test-user", "version": "1.0"}

    await s3_storage.upload(
        bucket="test-bucket",
        key="test.txt",
        content=b"data",
        metadata=metadata,
    )

    call_args = mock_s3_client.put_object.call_args[1]
    assert call_args["Metadata"] == metadata


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_content_type_detection(s3_storage, mock_s3_client):
    """Test content-type detection from filename."""
    # Test various file types
    test_cases = [
        ("file.json", "application/json"),
        ("file.pdf", "application/pdf"),
        ("file.png", "image/png"),
        ("file.unknown", "application/octet-stream"),  # Fallback
    ]

    for filename, expected_type in test_cases:
        await s3_storage.upload(
            bucket="test-bucket",
            key=f"files/{filename}",
            content=b"data",
            filename=filename,
        )

        call_args = mock_s3_client.put_object.call_args[1]
        assert call_args["ContentType"] == expected_type


# Download Tests


@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_success(s3_storage, mock_s3_client):
    """Test download returns correct bytes."""
    expected_content = b"downloaded file content"

    # Mock streaming response
    mock_body = AsyncMock()
    mock_body.__aenter__ = AsyncMock(return_value=mock_body)
    mock_body.__aexit__ = AsyncMock()
    mock_body.read = AsyncMock(return_value=expected_content)

    mock_s3_client.get_object.return_value = {"Body": mock_body}

    result = await s3_storage.download(bucket="test-bucket", key="test-file.txt")

    assert result == expected_content
    mock_s3_client.get_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-file.txt",
    )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_object_not_found(s3_storage, mock_s3_client):
    """Test download raises ObjectNotFoundError when object doesn't exist."""
    error_response = {"Error": {"Code": "NoSuchKey"}}
    mock_s3_client.get_object.side_effect = ClientError(error_response, "GetObject")

    with pytest.raises(ObjectNotFoundError) as exc_info:
        await s3_storage.download(bucket="test-bucket", key="missing.txt")

    assert exc_info.value.bucket == "test-bucket"
    assert exc_info.value.key == "missing.txt"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_bucket_not_found(s3_storage, mock_s3_client):
    """Test download raises BucketNotFoundError when bucket doesn't exist."""
    error_response = {"Error": {"Code": "NoSuchBucket"}}
    mock_s3_client.get_object.side_effect = ClientError(error_response, "GetObject")

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage.download(bucket="missing-bucket", key="file.txt")

    assert exc_info.value.bucket == "missing-bucket"


@pytest.mark.unit
@pytest.mark.asyncio
async def test_download_generic_error(s3_storage, mock_s3_client):
    """Test download raises DownloadError on other failures."""
    error_response = {"Error": {"Code": "InternalError"}}
    mock_s3_client.get_object.side_effect = ClientError(error_response, "GetObject")

    with pytest.raises(DownloadError):
        await s3_storage.download(bucket="test-bucket", key="file.txt")


# Delete Tests


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_success(s3_storage, mock_s3_client):
    """Test delete returns True on success."""
    result = await s3_storage.delete(bucket="test-bucket", key="test-file.txt")

    assert result is True
    mock_s3_client.delete_object.assert_called_once_with(
        Bucket="test-bucket",
        Key="test-file.txt",
    )


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_non_existent_object(s3_storage, mock_s3_client):
    """Test delete handles non-existent objects gracefully."""
    # S3 delete_object returns success even if object doesn't exist
    result = await s3_storage.delete(bucket="test-bucket", key="missing.txt")

    assert result is True


@pytest.mark.unit
@pytest.mark.asyncio
async def test_delete_bucket_not_found(s3_storage, mock_s3_client):
    """Test delete raises BucketNotFoundError when bucket doesn't exist."""
    error_response = {"Error": {"Code": "NoSuchBucket"}}
    mock_s3_client.delete_object.side_effect = ClientError(
        error_response, "DeleteObject"
    )

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage.delete(bucket="missing-bucket", key="file.txt")

    assert exc_info.value.bucket == "missing-bucket"


# Retry Logic Tests


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_on_transient_error(s3_storage, mock_s3_client):
    """Test retry logic on transient failures."""
    content = b"test"

    # First two calls fail, third succeeds
    error_response = {"Error": {"Code": "503"}}
    mock_s3_client.put_object.side_effect = [
        ClientError(error_response, "PutObject"),
        ClientError(error_response, "PutObject"),
        None,  # Success on third attempt
    ]

    result = await s3_storage.upload(
        bucket="test-bucket",
        key="test.txt",
        content=content,
    )

    # Should have called 3 times (2 retries + 1 success)
    assert mock_s3_client.put_object.call_count == 3
    assert isinstance(result, UploadResult)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_retry_exhausted_raises_error(s3_storage, mock_s3_client):
    """Test retry logic raises error after max retries."""
    error_response = {"Error": {"Code": "503"}}
    mock_s3_client.put_object.side_effect = ClientError(error_response, "PutObject")

    with pytest.raises(UploadError):
        await s3_storage.upload(
            bucket="test-bucket",
            key="test.txt",
            content=b"data",
        )

    # Should have called 3 times (max retries)
    assert mock_s3_client.put_object.call_count == 3


@pytest.mark.unit
@pytest.mark.asyncio
async def test_connection_error_wrapped(s3_storage, mock_s3_client):
    """Test BotoCoreError is wrapped in ConnectionError."""
    mock_s3_client.put_object.side_effect = BotoCoreError()

    with pytest.raises(ConnectionError):
        await s3_storage.upload(
            bucket="test-bucket",
            key="test.txt",
            content=b"data",
        )


# Bucket Validation Tests


@pytest.mark.unit
@pytest.mark.asyncio
async def test_validate_bucket_success(s3_storage, mock_s3_client):
    """Test _validate_bucket with existing bucket."""
    # head_bucket succeeds (no exception)
    await s3_storage._validate_bucket("test-bucket")

    mock_s3_client.head_bucket.assert_called_once_with(Bucket="test-bucket")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_validate_bucket_not_found(s3_storage, mock_s3_client):
    """Test _validate_bucket raises BucketNotFoundError on non-existent bucket."""
    error_response = {"Error": {"Code": "404"}}
    mock_s3_client.head_bucket.side_effect = ClientError(error_response, "HeadBucket")

    with pytest.raises(BucketNotFoundError) as exc_info:
        await s3_storage._validate_bucket("missing-bucket")

    assert exc_info.value.bucket == "missing-bucket"


# Content-Type Detection Tests


@pytest.mark.unit
def test_detect_content_type():
    """Test content-type detection from filename."""
    storage = S3Storage()

    # Test various file types
    assert storage._detect_content_type("file.txt") == "text/plain"
    assert storage._detect_content_type("file.json") == "application/json"
    assert storage._detect_content_type("file.pdf") == "application/pdf"
    assert storage._detect_content_type("file.png") == "image/png"
    assert storage._detect_content_type("file.jpg") == "image/jpeg"
    assert storage._detect_content_type("file.html") == "text/html"

    # Test fallback for unknown types
    assert storage._detect_content_type("file.unknown") == "application/octet-stream"
    assert storage._detect_content_type("noextension") == "application/octet-stream"


# Edge Cases


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_empty_file(s3_storage, mock_s3_client):
    """Test upload with empty bytes content."""
    result = await s3_storage.upload(
        bucket="test-bucket",
        key="empty.txt",
        content=b"",
    )

    assert result.size == 0
    assert isinstance(result, UploadResult)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_upload_special_characters_in_key(s3_storage, mock_s3_client):
    """Test upload with special characters in key."""
    key = "files/test file with spaces.txt"

    await s3_storage.upload(
        bucket="test-bucket",
        key=key,
        content=b"data",
    )

    call_args = mock_s3_client.put_object.call_args[1]
    assert call_args["Key"] == key
