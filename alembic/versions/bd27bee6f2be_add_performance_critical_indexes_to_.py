"""Add performance-critical indexes to system_events table

This migration adds specialized indexes for high-performance queries:
1. Field-specific change queries with timestamp ordering
2. User activity audit trails with conditional index
3. Event categorization for fast filtering

Revision ID: bd27bee6f2be
Revises: c75cea6cd8e3
Create Date: 2025-08-21 21:13:46.133845

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "bd27bee6f2be"
down_revision: str | Sequence[str] | None = "c75cea6cd8e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add performance-critical indexes to system_events table."""

    # Index for field-specific change queries
    # Optimizes queries like: SELECT * FROM system_events
    # WHERE entity_type = 'User' AND entity_id = ? AND field_name = 'email'
    # ORDER BY timestamp DESC
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_system_events_field_changes
        ON system_events(entity_type, entity_id, field_name, timestamp DESC)
    """)

    # Replace the existing basic user activity index with an enhanced version
    # Drop the old index first
    op.execute("DROP INDEX IF EXISTS ix_system_events_user_activity")

    # Create enhanced conditional index for user activity audit trails
    # Only indexes rows where user_id IS NOT NULL to save space
    # Uses descending timestamp order for better performance
    # Optimizes queries like: SELECT * FROM system_events
    # WHERE user_id = ? ORDER BY timestamp DESC
    op.execute("""
        CREATE INDEX ix_system_events_user_activity_enhanced
        ON system_events(user_id, timestamp DESC)
        WHERE user_id IS NOT NULL
    """)

    # Index for event categorization
    # Optimizes queries like: SELECT * FROM system_events
    # WHERE event_category = 'change' AND event_type = 'user.updated'
    op.execute("""
        CREATE INDEX IF NOT EXISTS ix_system_events_category
        ON system_events(event_category, event_type)
    """)


def downgrade() -> None:
    """Remove performance-critical indexes and restore original user activity index."""

    # Drop the performance-critical indexes
    op.execute("DROP INDEX IF EXISTS ix_system_events_category")
    op.execute("DROP INDEX IF EXISTS ix_system_events_user_activity_enhanced")
    op.execute("DROP INDEX IF EXISTS ix_system_events_field_changes")

    # Restore the original basic user activity index
    op.execute("""
        CREATE INDEX ix_system_events_user_activity
        ON system_events(user_id, timestamp)
    """)
