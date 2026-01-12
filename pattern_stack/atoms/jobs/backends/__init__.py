"""Job queue backends for the Pattern Stack jobs subsystem.

This package provides swappable backends for the job queue:
- InMemoryBackend: For development and testing
- DatabaseBackend: For production with PostgreSQL persistence
"""

from pattern_stack.atoms.jobs.backends.database import DatabaseBackend
from pattern_stack.atoms.jobs.backends.memory import InMemoryBackend

__all__ = [
    "DatabaseBackend",
    "InMemoryBackend",
]
