"""Database base stub for testing infrastructure."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


class DatabaseEngine:
    """Stub database engine."""

    _engine = None

    def reset(self) -> None:
        """Reset the database engine instance."""
        self._engine = None


_db_engine = DatabaseEngine()
