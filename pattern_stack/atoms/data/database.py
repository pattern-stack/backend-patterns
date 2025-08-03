"""Database engine stub for testing infrastructure."""


class DatabaseEngine:
    """Stub database engine."""

    _engine = None

    def reset(self) -> None:
        """Reset the database engine instance."""
        self._engine = None


_db_engine = DatabaseEngine()
