"""Tests for jobs subsystem protocol."""

from __future__ import annotations

import pytest

from pattern_stack.atoms.jobs.backends.database import DatabaseBackend
from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend
from pattern_stack.atoms.jobs.protocol import JobQueue


class TestJobQueueProtocol:
    """Tests for JobQueue protocol compliance."""

    def test_memory_backend_implements_protocol(self) -> None:
        """Test that InMemoryBackend implements JobQueue protocol."""
        # Check that the class has all required methods
        backend = InMemoryBackend()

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

    def test_database_backend_implements_protocol(self) -> None:
        """Test that DatabaseBackend implements JobQueue protocol."""
        # DatabaseBackend requires a session factory - we just check methods exist

        # Verify required methods exist on the class
        assert hasattr(DatabaseBackend, "enqueue")
        assert hasattr(DatabaseBackend, "dequeue")
        assert hasattr(DatabaseBackend, "complete")
        assert hasattr(DatabaseBackend, "fail")
        assert hasattr(DatabaseBackend, "register_handler")
        assert hasattr(DatabaseBackend, "get_handler")
        assert hasattr(DatabaseBackend, "get_job")

    def test_protocol_is_runtime_checkable(self) -> None:
        """Test that JobQueue protocol is runtime checkable."""
        # The @runtime_checkable decorator should allow isinstance checks
        # Note: Protocol isinstance checks only verify method existence, not signatures
        backend = InMemoryBackend()

        # This should work because JobQueue is @runtime_checkable
        # and InMemoryBackend has all required methods
        assert isinstance(backend, JobQueue)

    def test_non_queue_fails_protocol_check(self) -> None:
        """Test that non-queue objects fail protocol check."""

        class NotAQueue:
            pass

        obj = NotAQueue()
        assert not isinstance(obj, JobQueue)

    def test_partial_implementation_fails(self) -> None:
        """Test that partial implementations fail protocol check."""

        class PartialQueue:
            async def enqueue(self, job_type: str, payload: dict) -> None:
                pass

            # Missing other required methods

        obj = PartialQueue()
        assert not isinstance(obj, JobQueue)
