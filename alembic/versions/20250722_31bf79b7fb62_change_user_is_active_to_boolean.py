"""change_user_is_active_to_boolean

Revision ID: 31bf79b7fb62
Revises: 14b928bdb787
Create Date: 2025-07-22 11:06:21.066083

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "31bf79b7fb62"
down_revision: str | Sequence[str] | None = "14b928bdb787"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # Convert existing integer values to boolean before changing column type
    op.execute("UPDATE users SET is_active = CASE WHEN is_active = 0 THEN FALSE ELSE TRUE END")

    # Alter column type from integer to boolean
    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Integer(),
        type_=sa.Boolean(),
        existing_nullable=True,
        postgresql_using="is_active::boolean",
    )


def downgrade() -> None:
    """Downgrade schema."""
    # Alter column type from boolean to integer
    op.alter_column(
        "users",
        "is_active",
        existing_type=sa.Boolean(),
        type_=sa.Integer(),
        existing_nullable=True,
        postgresql_using="CASE WHEN is_active THEN 1 ELSE 0 END",
    )
