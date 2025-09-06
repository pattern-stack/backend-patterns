"""add_reference_number_sequences_for_be65

Revision ID: 08b31c2888d5
Revises: bd27bee6f2be
Create Date: 2025-09-02 18:42:59.825894

Creates PostgreSQL sequences for reference number generation (BE-65).
SQLite uses a counter table that's created at runtime, so no migration needed.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "08b31c2888d5"
down_revision: str | None = "bd27bee6f2be"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create sequences for all tables that use reference numbers."""
    # Only create sequences for PostgreSQL
    connection = op.get_bind()
    if connection.dialect.name != "postgresql":
        return

    # List of tables that use reference numbers
    # These correspond to patterns that inherit from ReferenceNumberMixin
    tables_with_references = [
        # Core pattern test tables
        "test_catalog_patterns",
        "test_actor_patterns",
        "test_categorical_patterns",
        "test_relations",  # Changed from test_relational_patterns
        "test_event_patterns",
        # Feature tables (if they use patterns with reference numbers)
        "users",  # If using ActorPattern
        "categories",  # If using CategoricalPattern
        # Add more tables as they are created with reference numbers
    ]

    # Create a sequence for each table
    for table_name in tables_with_references:
        sequence_name = f"{table_name}_ref_seq"

        # Check if table exists before creating sequence
        # This makes the migration more robust
        table_exists = connection.execute(
            sa.text(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.tables "
                "  WHERE table_schema = 'public' "
                "  AND table_name = :table_name"
                ")"
            ),
            {"table_name": table_name},
        ).scalar()

        if table_exists:
            # Create sequence if it doesn't exist
            connection.execute(
                sa.text(f"CREATE SEQUENCE IF NOT EXISTS {sequence_name} START WITH 1")
            )

            # If there are existing rows with reference numbers,
            # set the sequence to continue from the highest number
            max_ref_query = sa.text(
                f"SELECT MAX(CAST(SUBSTRING(reference_number FROM '[0-9]+$') AS INTEGER)) "
                f"FROM {table_name} "
                f"WHERE reference_number IS NOT NULL"
            )

            try:
                max_ref = connection.execute(max_ref_query).scalar()
                if max_ref:
                    # Set sequence to continue from the next number
                    connection.execute(
                        sa.text(
                            f"ALTER SEQUENCE {sequence_name} RESTART WITH {max_ref + 1}"
                        )
                    )
            except Exception:
                # Table might not have reference_number column yet, which is fine
                pass

    # Also update the reference_number columns to be nullable if they aren't already
    # This supports test fixtures and backward compatibility
    for table_name in tables_with_references:
        table_exists = connection.execute(
            sa.text(
                "SELECT EXISTS ("
                "  SELECT FROM information_schema.tables "
                "  WHERE table_schema = 'public' "
                "  AND table_name = :table_name"
                ")"
            ),
            {"table_name": table_name},
        ).scalar()

        if table_exists:
            # Check if reference_number column exists and is NOT NULL
            column_info = connection.execute(
                sa.text(
                    "SELECT is_nullable "
                    "FROM information_schema.columns "
                    "WHERE table_schema = 'public' "
                    "AND table_name = :table_name "
                    "AND column_name = 'reference_number'"
                ),
                {"table_name": table_name},
            ).first()

            if column_info and column_info[0] == "NO":
                # Make the column nullable
                op.alter_column(
                    table_name,
                    "reference_number",
                    nullable=True,
                    existing_type=sa.String(50),
                )


def downgrade() -> None:
    """Remove sequences for reference number generation."""
    # Only drop sequences for PostgreSQL
    connection = op.get_bind()
    if connection.dialect.name != "postgresql":
        return

    tables_with_references = [
        "test_catalog_patterns",
        "test_actor_patterns",
        "test_categorical_patterns",
        "test_relations",  # Changed from test_relational_patterns
        "test_event_patterns",
        "users",
        "categories",
    ]

    # Drop sequences
    for table_name in tables_with_references:
        sequence_name = f"{table_name}_ref_seq"
        connection.execute(sa.text(f"DROP SEQUENCE IF EXISTS {sequence_name}"))

    # Optionally make reference_number columns NOT NULL again
    # (commented out as this could cause issues with existing NULL values)
    # for table_name in tables_with_references:
    #     table_exists = connection.execute(...).scalar()
    #     if table_exists and has_reference_column:
    #         op.alter_column(
    #             table_name,
    #             'reference_number',
    #             nullable=False,
    #             existing_type=sa.String(50)
    #         )
