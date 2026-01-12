"""SQL client implementations for semantic layer.

This module provides database-specific SQL clients that satisfy MetricFlow's
SqlClient protocol. These clients handle SQL rendering and dialect-specific
syntax, while actual query execution is performed via SQLAlchemy.

Available Clients:
    - PostgresSqlClient: PostgreSQL-compatible client

Usage:
    from pattern_stack.atoms.semantic.clients import PostgresSqlClient

    # Create client for SQL generation
    client = PostgresSqlClient()

    # Use with SemanticEngine (handled internally)
    engine = SemanticEngine(Base, database_url="postgresql://...")
"""

from pattern_stack.atoms.semantic.clients.base import SqlClientBase

__all__ = ["SqlClientBase"]

# Conditional exports based on MetricFlow availability
try:
    from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

    __all__ += ["PostgresSqlClient"]

    # Re-export for importers
    PostgresSqlClient = PostgresSqlClient
except ImportError:
    # MetricFlow not installed - clients unavailable
    pass
