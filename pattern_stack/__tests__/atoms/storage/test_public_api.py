"""Unit tests for storage subsystem public API."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest


@pytest.mark.asyncio
async def test_all_exports_accessible() -> None:
    """Verify all items in __all__ can be imported."""
    from pattern_stack.atoms.storage import (
        BucketNotFoundError,
        ConnectionError,
        DownloadError,
        FileMetadata,
        ObjectNotFoundError,
        StorageBase,
        StorageError,
        UploadError,
        UploadResult,
        get_storage,
        reset_storage,
        storage_delete,
        storage_download,
        storage_get_url,
        storage_list,
        storage_upload,
    )

    # Base class
    assert StorageBase is not None

    # Factory functions
    assert callable(get_storage)
    assert callable(reset_storage)

    # Schemas
    assert UploadResult is not None
    assert FileMetadata is not None

    # Exceptions
    assert issubclass(StorageError, Exception)
    assert issubclass(BucketNotFoundError, StorageError)
    assert issubclass(ObjectNotFoundError, StorageError)
    assert issubclass(UploadError, StorageError)
    assert issubclass(DownloadError, StorageError)
    assert issubclass(ConnectionError, StorageError)

    # Convenience functions
    assert callable(storage_upload)
    assert callable(storage_download)
    assert callable(storage_delete)
    assert callable(storage_get_url)
    assert callable(storage_list)


@pytest.mark.asyncio
async def test_storage_upload_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_upload calls get_storage().upload()."""
    from pattern_stack.atoms.storage import UploadResult, storage_upload
    from pattern_stack.atoms.storage.base import StorageBase

    # Create mock storage instance
    mock_storage = AsyncMock(spec=StorageBase)
    mock_result = UploadResult(
        bucket="uploads",
        key="attachments/test.txt",
        url="https://example.com/test.txt",
        size=100,
        content_type="text/plain",
        metadata={},
    )
    mock_storage.upload.return_value = mock_result

    # Mock get_storage() to return mock instance
    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    # Call convenience function
    result = await storage_upload(
        file=b"test", category="attachments", filename="test.txt"
    )

    # Verify
    assert result == mock_result
    mock_storage.upload.assert_awaited_once_with(
        file=b"test", category="attachments", filename="test.txt", metadata=None
    )


@pytest.mark.asyncio
async def test_storage_download_calls_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify storage_download calls get_storage().download()."""
    from pattern_stack.atoms.storage import storage_download
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.download.return_value = b"file content"

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    result = await storage_download("uploads", "test.txt")

    assert result == b"file content"
    mock_storage.download.assert_awaited_once_with("uploads", "test.txt")


@pytest.mark.asyncio
async def test_storage_delete_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_delete calls get_storage().delete()."""
    from pattern_stack.atoms.storage import storage_delete
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.delete.return_value = True

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    result = await storage_delete("uploads", "test.txt")

    assert result is True
    mock_storage.delete.assert_awaited_once_with("uploads", "test.txt")


@pytest.mark.asyncio
async def test_storage_get_url_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_get_url calls get_storage().get_presigned_url()."""
    from pattern_stack.atoms.storage import storage_get_url
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.get_presigned_url.return_value = "https://example.com/presigned"

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    result = await storage_get_url("uploads", "test.txt", expires_in=3600)

    assert result == "https://example.com/presigned"
    mock_storage.get_presigned_url.assert_awaited_once_with("uploads", "test.txt", 3600)


@pytest.mark.asyncio
async def test_storage_list_calls_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_list calls get_storage().list_files()."""
    from pattern_stack.atoms.storage import FileMetadata, storage_list
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_files = [
        FileMetadata(
            bucket="uploads",
            key="file1.txt",
            size=100,
            content_type="text/plain",
            last_modified="2025-01-01T00:00:00Z",
            etag="abc123",
        )
    ]
    mock_storage.list_files.return_value = mock_files

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    result = await storage_list("uploads", prefix="test/")

    assert result == mock_files
    mock_storage.list_files.assert_awaited_once_with("uploads", "test/")


@pytest.mark.asyncio
async def test_storage_upload_with_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify metadata is passed through to storage.upload()."""
    from pattern_stack.atoms.storage import UploadResult, storage_upload
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_result = UploadResult(
        bucket="uploads",
        key="test.txt",
        url="https://example.com/test.txt",
        size=100,
        content_type="text/plain",
        metadata={"author": "test"},
    )
    mock_storage.upload.return_value = mock_result

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    metadata = {"author": "test", "version": "1.0"}
    await storage_upload(
        file=b"test", category="attachments", filename="test.txt", metadata=metadata
    )

    mock_storage.upload.assert_awaited_once()
    call_kwargs = mock_storage.upload.await_args.kwargs
    assert call_kwargs["metadata"] == metadata


@pytest.mark.asyncio
async def test_convenience_functions_are_async() -> None:
    """Verify all convenience functions are coroutines."""
    import inspect

    from pattern_stack.atoms.storage import (
        storage_delete,
        storage_download,
        storage_get_url,
        storage_list,
        storage_upload,
    )

    assert inspect.iscoroutinefunction(storage_upload)
    assert inspect.iscoroutinefunction(storage_download)
    assert inspect.iscoroutinefunction(storage_delete)
    assert inspect.iscoroutinefunction(storage_get_url)
    assert inspect.iscoroutinefunction(storage_list)


@pytest.mark.asyncio
async def test_storage_list_default_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    """Verify storage_list uses empty string when prefix is None."""
    from pattern_stack.atoms.storage import storage_list
    from pattern_stack.atoms.storage.base import StorageBase

    mock_storage = AsyncMock(spec=StorageBase)
    mock_storage.list_files.return_value = []

    monkeypatch.setattr("pattern_stack.atoms.storage.get_storage", lambda: mock_storage)

    await storage_list("uploads", prefix=None)

    mock_storage.list_files.assert_awaited_once_with("uploads", "")
