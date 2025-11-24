"""Unit tests for storage sync utilities."""

from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import AsyncMock, MagicMock

import pytest

from pattern_stack.atoms.storage.exceptions import StorageError
from pattern_stack.atoms.storage.sync import (
    RollbackError,
    SyncError,
    delete_with_cleanup,
    upload_with_transaction,
)

if TYPE_CHECKING:
    from pytest import LogCaptureFixture


@pytest.fixture
def mock_storage() -> AsyncMock:
    """Mock storage backend."""
    storage = AsyncMock()
    storage.upload = AsyncMock()
    storage.delete = AsyncMock()
    return storage


@pytest.fixture
def mock_session() -> AsyncMock:
    """Mock SQLAlchemy async session."""
    session = AsyncMock()
    session.commit = AsyncMock()
    session.delete = AsyncMock()
    return session


@pytest.fixture
def mock_record() -> MagicMock:
    """Mock database record."""
    record = MagicMock()
    record.id = "test-id-123"
    return record


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_success(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test successful upload and DB record creation."""
    # Mock get_storage to return our mock
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    # Mock create_record callable
    async def create_record() -> MagicMock:
        return mock_record

    # Execute
    result = await upload_with_transaction(
        db=mock_session,
        file_data=b"test content",
        object_key="test/file.txt",
        category="attachments",
        create_record=create_record,
        content_type="text/plain",
    )

    # Verify storage upload was called
    mock_storage.upload.assert_called_once_with(
        file_data=b"test content",
        object_key="test/file.txt",
        category="attachments",
        metadata=None,
        content_type="text/plain",
    )

    # Verify session commit was called
    mock_session.commit.assert_called_once()

    # Verify correct record returned
    assert result is mock_record


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_storage_failure(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test upload failure raises SyncError and prevents DB commit."""
    # Mock storage failure
    mock_storage.upload.side_effect = StorageError("S3 connection failed")
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    async def create_record() -> MagicMock:
        return MagicMock()

    # Execute and verify exception
    with pytest.raises(SyncError, match="Failed to upload to storage"):
        await upload_with_transaction(
            db=mock_session,
            file_data=b"test content",
            object_key="test/file.txt",
            category="attachments",
            create_record=create_record,
        )

    # Verify DB commit was never called
    mock_session.commit.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_db_failure_with_rollback(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test DB failure triggers storage rollback."""
    # Mock successful upload but failed commit
    mock_session.commit.side_effect = Exception("DB constraint violation")
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    async def create_record() -> MagicMock:
        return MagicMock()

    # Execute and verify exception
    with pytest.raises(Exception, match="DB constraint violation"):
        await upload_with_transaction(
            db=mock_session,
            file_data=b"test content",
            object_key="test/file.txt",
            category="attachments",
            create_record=create_record,
        )

    # Verify storage upload was called
    mock_storage.upload.assert_called_once()

    # Verify rollback (delete) was called
    mock_storage.delete.assert_called_once_with(
        object_key="test/file.txt", category="attachments"
    )


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_db_failure_rollback_fails(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: LogCaptureFixture,
) -> None:
    """Test RollbackError when both DB and storage rollback fail."""
    import logging

    caplog.set_level(logging.CRITICAL)

    # Mock DB failure and storage rollback failure
    mock_session.commit.side_effect = Exception("DB constraint violation")
    mock_storage.delete.side_effect = StorageError("S3 delete failed")
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    async def create_record() -> MagicMock:
        return MagicMock()

    # Execute and verify RollbackError
    with pytest.raises(RollbackError, match="Orphaned object"):
        await upload_with_transaction(
            db=mock_session,
            file_data=b"test content",
            object_key="test/file.txt",
            category="attachments",
            create_record=create_record,
        )

    # Verify critical log about orphaned object
    assert any(
        "orphaned object in storage" in record.message.lower()
        for record in caplog.records
        if record.levelname == "CRITICAL"
    )


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_with_metadata(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test upload with custom metadata."""
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    metadata = {"author": "test-user", "tags": "important"}

    async def create_record() -> MagicMock:
        return mock_record

    await upload_with_transaction(
        db=mock_session,
        file_data=b"test content",
        object_key="test/file.txt",
        category="documents",
        create_record=create_record,
        metadata=metadata,
        content_type="application/pdf",
    )

    # Verify metadata was passed to storage
    mock_storage.upload.assert_called_once_with(
        file_data=b"test content",
        object_key="test/file.txt",
        category="documents",
        metadata=metadata,
        content_type="application/pdf",
    )


@pytest.mark.asyncio
@pytest.mark.unit
async def test_delete_with_cleanup_success(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test successful DB delete and storage cleanup."""
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    await delete_with_cleanup(
        db=mock_session,
        record=mock_record,
        object_key="test/file.txt",
        category="attachments",
    )

    # Verify DB delete was called first
    mock_session.delete.assert_called_once_with(mock_record)
    mock_session.commit.assert_called_once()

    # Verify storage cleanup was called
    mock_storage.delete.assert_called_once_with(
        object_key="test/file.txt", category="attachments"
    )


@pytest.mark.asyncio
@pytest.mark.unit
async def test_delete_with_cleanup_db_failure_prevents_storage_cleanup(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test DB delete failure prevents storage cleanup."""
    mock_session.commit.side_effect = Exception("DB deletion failed")
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    with pytest.raises(Exception, match="DB deletion failed"):
        await delete_with_cleanup(
            db=mock_session,
            record=mock_record,
            object_key="test/file.txt",
            category="attachments",
        )

    # Verify storage cleanup was NOT called (DB is source of truth)
    mock_storage.delete.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.unit
async def test_delete_with_cleanup_storage_failure_is_logged_only(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: LogCaptureFixture,
) -> None:
    """Test storage cleanup failure is logged but doesn't raise."""
    import logging

    caplog.set_level(logging.WARNING)

    # Mock storage cleanup failure (best-effort)
    mock_storage.delete.side_effect = StorageError("S3 delete failed")
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    # Should NOT raise - storage cleanup is best-effort
    await delete_with_cleanup(
        db=mock_session,
        record=mock_record,
        object_key="test/file.txt",
        category="attachments",
    )

    # Verify DB operations completed
    mock_session.delete.assert_called_once_with(mock_record)
    mock_session.commit.assert_called_once()

    # Verify warning was logged
    assert any(
        "storage cleanup failed" in record.message.lower()
        for record in caplog.records
        if record.levelname == "WARNING"
    )


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_logs_operations(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: LogCaptureFixture,
) -> None:
    """Test proper logging during successful upload."""
    import logging

    caplog.set_level(logging.INFO)
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    async def create_record() -> MagicMock:
        return mock_record

    await upload_with_transaction(
        db=mock_session,
        file_data=b"test content",
        object_key="test/file.txt",
        category="attachments",
        create_record=create_record,
    )

    # Verify logs
    messages = [record.message for record in caplog.records]
    assert any("Storage upload successful" in msg for msg in messages)
    assert any("Database record created successfully" in msg for msg in messages)


@pytest.mark.asyncio
@pytest.mark.unit
async def test_delete_with_cleanup_logs_operations(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    mock_record: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
    caplog: LogCaptureFixture,
) -> None:
    """Test proper logging during successful delete."""
    import logging

    caplog.set_level(logging.INFO)
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    await delete_with_cleanup(
        db=mock_session,
        record=mock_record,
        object_key="test/file.txt",
        category="attachments",
    )

    # Verify logs
    messages = [record.message for record in caplog.records]
    assert any("Database record deleted" in msg for msg in messages)
    assert any("Storage cleanup successful" in msg for msg in messages)


@pytest.mark.asyncio
@pytest.mark.unit
async def test_upload_with_transaction_callable_receives_no_args(
    mock_storage: AsyncMock,
    mock_session: AsyncMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test create_record callable is called without arguments."""
    monkeypatch.setattr(
        "pattern_stack.atoms.storage.sync.get_storage", lambda: mock_storage
    )

    call_tracker = {"called": False, "args": None, "kwargs": None}

    async def create_record(*args, **kwargs) -> MagicMock:  # type: ignore[no-untyped-def]
        call_tracker["called"] = True
        call_tracker["args"] = args
        call_tracker["kwargs"] = kwargs
        return MagicMock()

    await upload_with_transaction(
        db=mock_session,
        file_data=b"test content",
        object_key="test/file.txt",
        category="attachments",
        create_record=create_record,
    )

    # Verify callable was invoked without arguments
    assert call_tracker["called"] is True
    assert call_tracker["args"] == ()
    assert call_tracker["kwargs"] == {}
