"""initial setup with postgresql extensions

Revision ID: e1a45cfbe1a4
Revises:
Create Date: 2025-07-13 19:14:19.576455

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "e1a45cfbe1a4"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create PostgreSQL extensions
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "citext"')
    op.execute('CREATE EXTENSION IF NOT EXISTS "pg_trgm"')

    # Add a comment to track this was the initial setup
    op.execute("COMMENT ON EXTENSION \"uuid-ossp\" IS 'Initial setup by Alembic'")


def downgrade() -> None:
    """Downgrade schema."""
    # Note: We generally don't drop extensions on downgrade as they might be
    # used by other schemas or manually created objects
