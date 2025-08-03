"""Database fixtures for Pattern Stack applications.

This module provides database fixtures with different scopes and isolation levels
for comprehensive testing of Pattern Stack applications.

Key fixtures:
- db: Function-scoped fixture for complete isolation
- shared_db: Module-scoped fixture for performance
- postgres_fixtures: PostgreSQL-specific testing utilities

Usage:
    from pattern_stack.testing.fixtures import db, shared_db
    from pattern_stack.testing.fixtures.postgres import postgres_container
"""

from pattern_stack.testing.fixtures.database import db, shared_db

__all__ = [
    "db",
    "shared_db",
]
