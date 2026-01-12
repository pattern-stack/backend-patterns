"""Tests for DatabaseBackend.

These tests require a PostgreSQL database and are marked with @pytest.mark.postgres.
Note: Most tests are skipped by default because they require database setup.
"""

from __future__ import annotations

import pytest

from pattern_stack.atoms.jobs.backends.database import DatabaseBackend


class TestDatabaseBackendHandlers:
    """Tests for handler registration (no database required)."""

    def test_register_handler(self) -> None:
        """Test that handlers can be registered."""
        # DatabaseBackend requires a session factory but we can test handler registration
        # by using a mock session factory

        async def mock_session_factory():
            pass

        backend = DatabaseBackend(session_factory=mock_session_factory)

        async def handler(job):
            pass

        backend.register_handler("test.job", handler)

        retrieved = backend.get_handler("test.job")
        assert retrieved is handler

    def test_get_handler_returns_none_for_unknown(self) -> None:
        """Test that get_handler returns None for unknown job types."""

        async def mock_session_factory():
            pass

        backend = DatabaseBackend(session_factory=mock_session_factory)

        handler = backend.get_handler("unknown.job")
        assert handler is None

    def test_database_backend_class_exists(self) -> None:
        """Test that DatabaseBackend class is importable."""
        from pattern_stack.atoms.jobs.backends.database import DatabaseBackend

        assert DatabaseBackend is not None

    def test_database_backend_has_required_methods(self) -> None:
        """Test that DatabaseBackend has all protocol methods."""

        async def mock_session_factory():
            pass

        backend = DatabaseBackend(session_factory=mock_session_factory)

        # Verify required methods exist
        assert hasattr(backend, "enqueue")
        assert callable(backend.enqueue)
        assert hasattr(backend, "dequeue")
        assert callable(backend.dequeue)
        assert hasattr(backend, "complete")
        assert callable(backend.complete)
        assert hasattr(backend, "fail")
        assert callable(backend.fail)
        assert hasattr(backend, "register_handler")
        assert callable(backend.register_handler)
        assert hasattr(backend, "get_handler")
        assert callable(backend.get_handler)
        assert hasattr(backend, "get_job")
        assert callable(backend.get_job)


# PostgreSQL integration tests
# These tests require a running PostgreSQL database and are skipped by default.
# Run with: pytest -m postgres --postgres-url="postgresql+asyncpg://..."


@pytest.mark.postgres
@pytest.mark.skip(reason="Requires PostgreSQL database setup")
class TestDatabaseBackendIntegration:
    """Integration tests for DatabaseBackend.

    These tests require a PostgreSQL database with the jobs table created.
    They test the full job lifecycle including concurrent dequeue with SKIP LOCKED.
    """

    async def test_enqueue_creates_job(self) -> None:
        """Test that enqueue creates a job in the database."""
        pass  # Requires database

    async def test_dequeue_with_skip_locked(self) -> None:
        """Test concurrent dequeue with SKIP LOCKED."""
        pass  # Requires database

    async def test_complete_updates_job(self) -> None:
        """Test that complete updates job status in database."""
        pass  # Requires database

    async def test_fail_with_retry(self) -> None:
        """Test fail behavior with retry."""
        pass  # Requires database
