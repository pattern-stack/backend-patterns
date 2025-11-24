"""Integration tests for storage sync utilities with real MinIO and PostgreSQL.

These tests require services to be running:
  make services-up

Mark: integration, minio, postgres
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

import pytest
from sqlalchemy import Column, String, select

from pattern_stack.atoms.data.database import Base
from pattern_stack.atoms.storage import get_storage
from pattern_stack.atoms.storage.sync import (
    delete_with_cleanup,
    upload_with_transaction,
)

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


# Test model for integration tests
class FileRecord(Base):
    """Simple file record for testing sync operations."""

    __tablename__ = "test_file_records"

    storage_key = Column(String, primary_key=True)
    storage_category = Column(String, nullable=False)
    filename = Column(String, nullable=False)


@pytest.mark.integration
@pytest.mark.minio
@pytest.mark.postgres
@pytest.mark.usefixtures("configure_storage_for_minio")
class TestSyncIntegration:
    """Integration tests for sync module with real services."""

    @pytest.mark.asyncio
    async def test_upload_with_transaction_success(self, db: AsyncSession) -> None:
        """Test successful upload and DB record creation with real services."""
        # Prepare test data
        file_data = b"Integration test file content"
        object_key = f"test/integration/{uuid4()}.txt"
        filename = "test_file.txt"

        # Define record creation function
        async def create_record() -> FileRecord:
            record = FileRecord(
                storage_key=object_key,
                storage_category="attachments",
                filename=filename,
            )
            db.add(record)
            await db.flush()  # Get the record with generated values
            return record

        # Execute sync upload
        result = await upload_with_transaction(
            db=db,
            file_data=file_data,
            object_key=object_key,
            category="attachments",
            create_record=create_record,
            content_type="text/plain",
        )

        # Verify DB record was created
        assert result.storage_key == object_key
        assert result.filename == filename

        # Verify file exists in storage
        storage = get_storage()
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == file_data

        # Cleanup - delete via sync to test both operations
        await delete_with_cleanup(
            db=db,
            record=result,
            object_key=object_key,
            category="attachments",
        )

    @pytest.mark.asyncio
    async def test_upload_with_transaction_db_rollback(self, db: AsyncSession) -> None:
        """Test that storage is rolled back when DB commit fails."""
        storage = get_storage()
        file_data = b"Test rollback scenario"
        object_key = f"test/rollback/{uuid4()}.txt"

        # Define record creation that will fail
        async def create_failing_record() -> FileRecord:
            # Create a record with duplicate primary key (will fail on commit)
            record = FileRecord(
                storage_key="duplicate-key-that-exists",
                storage_category="attachments",
                filename="test.txt",
            )
            db.add(record)
            await db.flush()

            # Add the duplicate (this should cause a failure)
            duplicate = FileRecord(
                storage_key="duplicate-key-that-exists",
                storage_category="attachments",
                filename="test2.txt",
            )
            db.add(duplicate)
            return duplicate

        # Execute and expect failure (DB integrity error)
        # Using BaseException to catch any DB-related error during commit
        with pytest.raises((Exception, BaseException)):
            await upload_with_transaction(
                db=db,
                file_data=file_data,
                object_key=object_key,
                category="attachments",
                create_record=create_failing_record,
            )

        # Verify storage was rolled back (file should NOT exist)
        from pattern_stack.atoms.storage.exceptions import ObjectNotFoundError

        with pytest.raises(ObjectNotFoundError):
            await storage.download(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_delete_with_cleanup_success(self, db: AsyncSession) -> None:
        """Test successful delete with storage cleanup."""
        storage = get_storage()
        file_data = b"File to be deleted"
        object_key = f"test/delete/{uuid4()}.txt"

        # First, create the file and record manually
        await storage.upload(
            file_data=file_data,
            object_key=object_key,
            category="attachments",
        )

        record = FileRecord(
            storage_key=object_key,
            storage_category="attachments",
            filename="delete_test.txt",
        )
        db.add(record)
        await db.commit()

        # Verify both exist
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == file_data

        stmt = select(FileRecord).where(FileRecord.storage_key == object_key)
        result = await db.execute(stmt)
        found_record = result.scalar_one()
        assert found_record is not None

        # Now delete with cleanup
        await delete_with_cleanup(
            db=db,
            record=found_record,
            object_key=object_key,
            category="attachments",
        )

        # Verify DB record is gone
        stmt = select(FileRecord).where(FileRecord.storage_key == object_key)
        result = await db.execute(stmt)
        assert result.scalar_one_or_none() is None

        # Verify storage file is gone
        from pattern_stack.atoms.storage.exceptions import ObjectNotFoundError

        with pytest.raises(ObjectNotFoundError):
            await storage.download(object_key, category="attachments")

    @pytest.mark.asyncio
    async def test_delete_with_cleanup_storage_failure_is_tolerated(
        self, db: AsyncSession
    ) -> None:
        """Test that storage cleanup failure doesn't prevent DB deletion."""
        object_key = f"test/nonexistent/{uuid4()}.txt"

        # Create DB record WITHOUT storage file (simulates orphaned record)
        record = FileRecord(
            storage_key=object_key,
            storage_category="attachments",
            filename="orphaned.txt",
        )
        db.add(record)
        await db.commit()

        # Delete with cleanup - storage cleanup will fail but shouldn't raise
        await delete_with_cleanup(
            db=db,
            record=record,
            object_key=object_key,
            category="attachments",
        )

        # Verify DB record is still deleted despite storage failure
        stmt = select(FileRecord).where(FileRecord.storage_key == object_key)
        result = await db.execute(stmt)
        assert result.scalar_one_or_none() is None

    @pytest.mark.asyncio
    async def test_upload_with_transaction_with_metadata(
        self, db: AsyncSession
    ) -> None:
        """Test upload with custom metadata in real storage."""
        file_data = b"File with metadata"
        object_key = f"test/metadata/{uuid4()}.txt"
        metadata = {
            "author": "integration-test",
            "version": "1.0",
        }

        async def create_record() -> FileRecord:
            record = FileRecord(
                storage_key=object_key,
                storage_category="attachments",
                filename="metadata_test.txt",
            )
            db.add(record)
            await db.flush()
            return record

        # Execute with metadata
        result = await upload_with_transaction(
            db=db,
            file_data=file_data,
            object_key=object_key,
            category="attachments",
            create_record=create_record,
            metadata=metadata,
            content_type="text/plain",
        )

        # Verify file was uploaded
        storage = get_storage()
        downloaded = await storage.download(object_key, category="attachments")
        assert downloaded == file_data

        # Cleanup
        await delete_with_cleanup(
            db=db, record=result, object_key=object_key, category="attachments"
        )

    @pytest.mark.asyncio
    async def test_multiple_uploads_in_sequence(self, db: AsyncSession) -> None:
        """Test multiple sequential uploads and deletes."""
        storage = get_storage()
        records = []

        # Upload multiple files
        for i in range(3):
            file_data = f"File {i} content".encode()
            object_key = f"test/sequence/{uuid4()}.txt"

            async def create_record(
                key: str = object_key, index: int = i
            ) -> FileRecord:
                record = FileRecord(
                    storage_key=key,
                    storage_category="attachments",
                    filename=f"file_{index}.txt",
                )
                db.add(record)
                await db.flush()
                return record

            result = await upload_with_transaction(
                db=db,
                file_data=file_data,
                object_key=object_key,
                category="attachments",
                create_record=create_record,
            )
            records.append((result, object_key))

        # Verify all files exist
        for _record, key in records:
            downloaded = await storage.download(key, category="attachments")
            assert len(downloaded) > 0

        # Delete all files
        for record, key in records:
            await delete_with_cleanup(
                db=db, record=record, object_key=key, category="attachments"
            )

        # Verify all are gone
        from pattern_stack.atoms.storage.exceptions import ObjectNotFoundError

        for _, key in records:
            with pytest.raises(ObjectNotFoundError):
                await storage.download(key, category="attachments")
