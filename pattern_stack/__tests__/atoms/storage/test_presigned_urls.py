"""Unit tests for presigned URL generation."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.storage.backends.s3 import S3Storage
from pattern_stack.atoms.storage.exceptions import (
    ObjectNotFoundError,
    PresignedUrlError,
    StorageError,
)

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
    client.generate_presigned_url = MagicMock(
        return_value="https://s3.example.com/bucket/key?signature=abc123"
    )
    client.exceptions = MagicMock()
    client.exceptions.NoSuchKey = type("NoSuchKey", (Exception,), {})
    return client


@pytest.mark.asyncio
async def test_get_presigned_url_basic(s3_storage, mock_s3_client):
    """Test basic presigned URL generation."""
    s3_storage._client = mock_s3_client

    url = await s3_storage.get_presigned_url("test-bucket", "test-key.txt")

    assert isinstance(url, str)
    assert url.startswith("https://")
    assert "signature" in url

    mock_s3_client.generate_presigned_url.assert_called_once()
    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args.kwargs["ClientMethod"] == "get_object"
    assert call_args.kwargs["Params"]["Bucket"] == "test-bucket"
    assert call_args.kwargs["Params"]["Key"] == "test-key.txt"
    assert call_args.kwargs["ExpiresIn"] == 3600  # Default expiration


@pytest.mark.asyncio
async def test_get_presigned_url_custom_expiration(s3_storage, mock_s3_client):
    """Test presigned URL with custom expiration time."""
    s3_storage._client = mock_s3_client

    url = await s3_storage.get_presigned_url(
        "test-bucket", "test-key.txt", expires_in=7200
    )

    assert isinstance(url, str)

    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args.kwargs["ExpiresIn"] == 7200


@pytest.mark.asyncio
async def test_get_presigned_url_content_disposition(s3_storage, mock_s3_client):
    """Test presigned URL with custom Content-Disposition header."""
    s3_storage._client = mock_s3_client

    disposition = 'attachment; filename="document.pdf"'
    url = await s3_storage.get_presigned_url(
        "test-bucket",
        "test-key.pdf",
        response_content_disposition=disposition,
    )

    assert isinstance(url, str)

    call_args = mock_s3_client.generate_presigned_url.call_args
    assert call_args.kwargs["Params"]["ResponseContentDisposition"] == disposition


@pytest.mark.asyncio
async def test_get_presigned_url_object_not_found(s3_storage, mock_s3_client):
    """Test error when object doesn't exist."""
    s3_storage._client = mock_s3_client
    mock_s3_client.generate_presigned_url.side_effect = (
        mock_s3_client.exceptions.NoSuchKey()
    )

    with pytest.raises(ObjectNotFoundError) as exc_info:
        await s3_storage.get_presigned_url("test-bucket", "nonexistent.txt")

    assert "nonexistent.txt" in str(exc_info.value)
    assert "test-bucket" in str(exc_info.value)


@pytest.mark.asyncio
async def test_get_presigned_url_client_not_initialized(s3_storage):
    """Test error when client not initialized."""
    # Client is None (not initialized)
    assert s3_storage._client is None

    with pytest.raises(StorageError) as exc_info:
        await s3_storage.get_presigned_url("test-bucket", "test-key.txt")

    assert "not initialized" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_get_presigned_url_generic_error(s3_storage, mock_s3_client):
    """Test error handling for generic exceptions."""
    s3_storage._client = mock_s3_client
    mock_s3_client.generate_presigned_url.side_effect = Exception("Network error")

    with pytest.raises(PresignedUrlError) as exc_info:
        await s3_storage.get_presigned_url("test-bucket", "test-key.txt")

    assert "Network error" in str(exc_info.value)


@pytest.mark.asyncio
async def test_get_presigned_url_all_parameters(s3_storage, mock_s3_client):
    """Test presigned URL with all parameters specified."""
    s3_storage._client = mock_s3_client

    url = await s3_storage.get_presigned_url(
        bucket="my-bucket",
        key="files/document.pdf",
        expires_in=1800,
        response_content_disposition='attachment; filename="report.pdf"',
    )

    assert isinstance(url, str)

    call_args = mock_s3_client.generate_presigned_url.call_args
    params = call_args.kwargs["Params"]

    assert params["Bucket"] == "my-bucket"
    assert params["Key"] == "files/document.pdf"
    assert params["ResponseContentDisposition"] == 'attachment; filename="report.pdf"'
    assert call_args.kwargs["ExpiresIn"] == 1800
