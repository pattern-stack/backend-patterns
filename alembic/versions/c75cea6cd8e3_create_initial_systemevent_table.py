"""Create initial SystemEvent table

Revision ID: c75cea6cd8e3
Revises:
Create Date: 2025-08-21 21:13:14.125691

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c75cea6cd8e3"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create SystemEvent table with basic indexes."""
    # Get database connection to check database type
    conn = op.get_bind()
    dialect_name = conn.dialect.name

    # Define UUID column type and defaults based on database
    if dialect_name == "postgresql":
        uuid_type = postgresql.UUID(as_uuid=True)
        uuid_default = sa.text("gen_random_uuid()")
        json_default = sa.text("'{}'::jsonb")
        timestamp_default = sa.text("CURRENT_TIMESTAMP")
    else:
        # SQLite and other databases
        uuid_type = sa.String(36)  # UUID as string
        uuid_default = None  # Will be handled by application
        json_default = sa.text("'{}'")
        timestamp_default = sa.text("CURRENT_TIMESTAMP")

    # Create system_events table
    op.create_table(
        "system_events",
        sa.Column(
            "id",
            uuid_type,
            primary_key=True,
            server_default=uuid_default,
            nullable=False,
        ),
        sa.Column(
            "event_category",
            sa.String(20),
            nullable=False,
        ),
        sa.Column(
            "event_type",
            sa.String(100),
            nullable=False,
        ),
        sa.Column(
            "entity_type",
            sa.String(50),
            nullable=False,
        ),
        sa.Column(
            "entity_id",
            uuid_type,
            nullable=False,
        ),
        sa.Column(
            "field_name",
            sa.String(50),
            nullable=True,
        ),
        sa.Column(
            "old_value",
            sa.JSON,
            nullable=True,
        ),
        sa.Column(
            "new_value",
            sa.JSON,
            nullable=True,
        ),
        sa.Column(
            "state_from",
            sa.String(50),
            nullable=True,
        ),
        sa.Column(
            "state_to",
            sa.String(50),
            nullable=True,
        ),
        sa.Column(
            "user_id",
            uuid_type,
            nullable=True,
        ),
        sa.Column(
            "event_metadata",
            sa.JSON,
            nullable=True,
            server_default=json_default,
        ),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=timestamp_default,
        ),
        sa.Column(
            "expires_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    # Create basic indexes from the model
    op.create_index(
        "ix_system_events_entity_lookup", "system_events", ["entity_type", "entity_id"]
    )
    op.create_index(
        "ix_system_events_event_type", "system_events", ["event_category", "event_type"]
    )
    op.create_index("ix_system_events_timestamp", "system_events", ["timestamp"])
    op.create_index("ix_system_events_expires", "system_events", ["expires_at"])
    op.create_index(
        "ix_system_events_user_activity", "system_events", ["user_id", "timestamp"]
    )
    op.create_index(
        "ix_system_events_entity_time",
        "system_events",
        ["entity_type", "entity_id", "timestamp"],
    )


def downgrade() -> None:
    """Drop SystemEvent table."""
    op.drop_table("system_events")
