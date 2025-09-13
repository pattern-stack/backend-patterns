"""Event storage backend implementations.

This package contains the various backend implementations for event storage:
- database: SQLAlchemy-based database storage (production)
- memory: In-memory storage (testing/development)
- redis: Redis-based storage (future)
"""

from pattern_stack.atoms.shared.events.backends.database import DatabaseEventStore
from pattern_stack.atoms.shared.events.backends.memory import MemoryEventStore

__all__ = [
    "DatabaseEventStore",
    "MemoryEventStore",
]
