"""Integration tests for storage subsystem with atoms layer."""

from __future__ import annotations

import pytest


def test_import_from_atoms_storage() -> None:
    """Verify imports from pattern_stack.atoms.storage work."""
    from pattern_stack.atoms.storage import (
        StorageBase,
        UploadResult,
        get_storage,
        storage_upload,
    )

    assert StorageBase is not None
    assert UploadResult is not None
    assert callable(get_storage)
    assert callable(storage_upload)


def test_import_storage_module() -> None:
    """Verify importing storage module works."""
    from pattern_stack.atoms import storage

    assert hasattr(storage, "get_storage")
    assert hasattr(storage, "storage_upload")
    assert hasattr(storage, "StorageBase")


def test_no_circular_imports() -> None:
    """Verify importing storage doesn't cause circular imports."""
    try:
        import pattern_stack.atoms.storage  # noqa: F401
    except ImportError as e:
        pytest.fail(f"Circular import detected: {e}")


@pytest.mark.asyncio
async def test_storage_loads_without_errors() -> None:
    """Verify storage subsystem loads cleanly."""
    from pattern_stack.atoms.storage import get_storage, reset_storage

    # Reset to force fresh initialization
    reset_storage()

    # Should load without errors (will use memory backend by default)
    storage = get_storage()
    assert storage is not None
