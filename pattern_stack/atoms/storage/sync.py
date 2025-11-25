"""Transactional coordination between storage operations and database records.

This module provides utilities for coordinating S3 uploads/deletes with database
transactions, ensuring consistency between object storage and database state.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeVar

from pattern_stack.atoms.shared.logging import get_logger
from pattern_stack.atoms.storage.exceptions import StorageError
from pattern_stack.atoms.storage.factory import get_storage

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from sqlalchemy.ext.asyncio import AsyncSession

logger = get_logger(__name__)

T = TypeVar("T")


class SyncError(StorageError):
    """Raised when storage operation fails during sync."""


class RollbackError(StorageError):
    """Raised when database fails AND storage rollback also fails."""


async def upload_with_transaction(
    db: AsyncSession,
    file_data: bytes,
    object_key: str,
    category: str,
    create_record: Callable[[], Awaitable[T]],
    metadata: dict[str, str] | None = None,
    content_type: str | None = None,
) -> T:
    """Upload file to storage and create database record transactionally.

    Uploads to S3 first, then creates DB record. If DB creation fails,
    automatically rolls back the S3 upload.

    Args:
        db: SQLAlchemy async session
        file_data: File content as bytes
        object_key: Storage object key/path
        category: Storage category for bucket routing
        create_record: Async callable that creates and returns the DB record
        metadata: Optional storage metadata
        content_type: Optional content type

    Returns:
        The created database record

    Raises:
        SyncError: If storage upload fails
        RollbackError: If DB fails AND storage rollback also fails

    Example:
        ```python
        file_record = await upload_with_transaction(
            db=db,
            file_data=file_bytes,
            object_key=f"files/{uuid4()}/{filename}",
            category="attachments",
            create_record=lambda: create_file_record(db, ...),
            content_type="application/pdf",
        )
        ```
    """
    storage = get_storage()

    # Step 1: Upload to storage first
    try:
        await storage.upload(
            file_data=file_data,
            object_key=object_key,
            category=category,
            metadata=metadata,
            content_type=content_type,
        )
        logger.info("Storage upload successful", extra={"object_key": object_key})
    except Exception as e:
        logger.error(
            "Storage upload failed",
            extra={"object_key": object_key, "error": str(e)},
        )
        raise SyncError(f"Failed to upload to storage: {e}") from e

    # Step 2: Create database record
    try:
        record = await create_record()
        await db.commit()
        logger.info(
            "Database record created successfully", extra={"object_key": object_key}
        )
        return record
    except Exception as db_error:
        # DB failed - attempt to rollback storage
        logger.error(
            "Database record creation failed, attempting storage rollback",
            extra={"object_key": object_key, "error": str(db_error)},
        )
        try:
            await storage.delete(object_key=object_key, category=category)
            logger.info("Storage rollback successful", extra={"object_key": object_key})
        except Exception as rollback_error:
            logger.critical(
                "Storage rollback failed - orphaned object in storage",
                extra={
                    "object_key": object_key,
                    "db_error": str(db_error),
                    "rollback_error": str(rollback_error),
                },
            )
            raise RollbackError(
                f"DB commit failed AND storage rollback failed. "
                f"Orphaned object: {object_key}"
            ) from rollback_error

        # Re-raise original DB error after successful rollback
        raise


async def delete_with_cleanup(
    db: AsyncSession,
    record: Any,
    object_key: str,
    category: str,
) -> None:
    """Delete database record and clean up storage object.

    Deletes DB record first (source of truth), then attempts storage cleanup.
    Storage cleanup is best-effort - failure is logged but doesn't prevent
    the DB deletion from succeeding.

    Args:
        db: SQLAlchemy async session
        record: Database record to delete (must be attached to session)
        object_key: Storage object key/path
        category: Storage category for bucket routing

    Example:
        ```python
        await delete_with_cleanup(
            db=db,
            record=file_record,
            object_key=file_record.storage_key,
            category=file_record.storage_category,
        )
        ```
    """
    storage = get_storage()

    # Step 1: Delete database record (source of truth)
    try:
        await db.delete(record)
        await db.commit()
        logger.info("Database record deleted", extra={"object_key": object_key})
    except Exception as e:
        logger.error(
            "Database deletion failed",
            extra={"object_key": object_key, "error": str(e)},
        )
        raise

    # Step 2: Best-effort storage cleanup
    try:
        await storage.delete(object_key=object_key, category=category)
        logger.info("Storage cleanup successful", extra={"object_key": object_key})
    except Exception as e:
        # Log but don't raise - storage cleanup is best-effort
        logger.warning(
            "Storage cleanup failed (best-effort)",
            extra={"object_key": object_key, "error": str(e)},
        )
