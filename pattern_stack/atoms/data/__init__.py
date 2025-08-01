"""Database foundation components for atomic architecture."""

from pattern_stack.atoms.data.base import Base
from pattern_stack.atoms.data.database import (
    check_database_health,
    get_engine,
    setup_database,
    shutdown_database,
)
from pattern_stack.atoms.data.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin
from pattern_stack.atoms.data.session import create_session, get_db

__all__ = [
    "Base",
    "SoftDeleteMixin",
    "TimestampMixin",
    "UUIDMixin",
    "check_database_health",
    "create_session",
    "get_db",
    "get_engine",
    "setup_database",
    "shutdown_database",
]
