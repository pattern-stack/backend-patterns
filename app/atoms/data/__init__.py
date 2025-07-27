"""Database foundation components for atomic architecture."""

from app.atoms.data.base import Base
from app.atoms.data.database import (
    check_database_health,
    get_engine,
    setup_database,
    shutdown_database,
)
from app.atoms.data.mixins import SoftDeleteMixin, TimestampMixin, UUIDMixin
from app.atoms.data.session import create_session, get_db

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
