"""Factory selection tests for storage subsystem."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.storage.factory import get_storage, reset_storage


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_returns_s3_storage() -> None:
    """Test factory defaults to S3 backend."""
    reset_storage()
    storage = get_storage()
    # S3Storage should be returned
    assert storage is not None
    assert hasattr(storage, "upload")
    assert hasattr(storage, "download")
    assert hasattr(storage, "delete")


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_singleton_behavior() -> None:
    """Test factory returns same instance on multiple calls."""
    reset_storage()
    storage1 = get_storage()
    storage2 = get_storage()
    assert storage1 is storage2


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_reset() -> None:
    """Test reset_storage creates new instance."""
    reset_storage()
    storage1 = get_storage()
    reset_storage()
    storage2 = get_storage()
    assert storage1 is not storage2


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_unknown_backend_raises_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Test unknown backend raises RuntimeError."""
    from pattern_stack.atoms.config.settings import Settings

    reset_storage()

    # Mock settings to return unknown backend
    def mock_get_settings() -> Settings:
        settings = Settings()
        # Use object.__setattr__ to bypass Pydantic validation
        object.__setattr__(settings, "STORAGE_BACKEND", "unknown")
        return settings

    import pattern_stack.atoms.storage.factory

    monkeypatch.setattr(
        pattern_stack.atoms.storage.factory,
        "get_settings",
        mock_get_settings,
    )

    with pytest.raises(ValueError, match="Unsupported storage backend: unknown"):
        get_storage()


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_returns_s3storage_instance() -> None:
    """Test factory returns S3Storage instance."""
    from pattern_stack.atoms.storage.backends.s3 import S3Storage

    reset_storage()
    storage = get_storage()
    assert isinstance(storage, S3Storage)


@pytest.mark.asyncio
@pytest.mark.unit
async def test_factory_logs_initialization(caplog: pytest.LogCaptureFixture) -> None:
    """Test factory logs backend initialization."""
    import logging

    caplog.set_level(logging.INFO)
    reset_storage()
    get_storage()

    # Check for initialization log messages
    assert any(
        "Initializing storage backend" in record.message for record in caplog.records
    )
    assert any(
        "Storage backend initialized" in record.message for record in caplog.records
    )
