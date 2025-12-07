"""Seed Registry - Tracks seeded entities for idempotency.

The registry maintains a mapping from seed_key to entity_id, enabling:
- Idempotent seeding: re-running a seed file won't duplicate data
- Reference resolution: seed specs can reference other entities by seed_key
- Lineage tracking: know which file/run created each entity
- Easy cleanup: delete seeded data without touching manually-created data

The registry is a separate table, keeping seed infrastructure out of domain models.
"""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import DateTime, Index, String, select
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.data.database import Base


class SeedRegistry(Base):
    """Registry table tracking seeded entities.

    Each row maps a seed_key to a created entity, enabling:
    - Idempotent operations (check before create)
    - Cross-entity references (lookup by seed_key)
    - Cleanup (delete by source_file)

    Attributes:
        seed_key: Unique identifier for this seed (e.g., "household:demo")
        entity_type: Model class name (e.g., "Household", "Transaction")
        entity_id: UUID of the created entity
        source_file: Path to the seed file that created this (optional)
        seeded_at: Timestamp when this was seeded
        seeded_by: User/context that ran the seed (optional)
    """

    __tablename__ = "seed_registry"

    seed_key: Mapped[str] = mapped_column(
        String(255),
        primary_key=True,
        doc="Unique seed identifier (e.g., 'household:demo')",
    )
    entity_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Model class name (e.g., 'Household')",
    )
    entity_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        doc="UUID of the created entity",
    )
    source_file: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        doc="Path to seed file that created this",
    )
    seeded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        doc="When this entity was seeded",
    )
    seeded_by: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="User/context that ran the seed",
    )

    __table_args__ = (
        # Fast reverse lookup: given an entity, find its seed_key
        Index("ix_seed_registry_entity", "entity_type", "entity_id", unique=True),
    )

    # =========================================================================
    # Registry Operations
    # =========================================================================

    @classmethod
    async def lookup(cls, db: AsyncSession, seed_key: str) -> UUID | None:
        """Look up entity_id by seed_key.

        Args:
            db: Database session
            seed_key: The seed key to look up

        Returns:
            Entity UUID if found, None otherwise
        """
        result = await db.execute(select(cls.entity_id).where(cls.seed_key == seed_key))
        return result.scalar_one_or_none()

    @classmethod
    async def exists(cls, db: AsyncSession, seed_key: str) -> bool:
        """Check if a seed_key already exists.

        Args:
            db: Database session
            seed_key: The seed key to check

        Returns:
            True if seed_key exists in registry
        """
        result = await db.execute(
            select(cls.seed_key).where(cls.seed_key == seed_key).limit(1)
        )
        return result.scalar_one_or_none() is not None

    @classmethod
    async def register(
        cls,
        db: AsyncSession,
        seed_key: str,
        entity_type: str,
        entity_id: UUID,
        source_file: str | None = None,
        seeded_by: str | None = None,
    ) -> "SeedRegistry":
        """Register a newly seeded entity.

        Args:
            db: Database session
            seed_key: Unique identifier for this seed
            entity_type: Model class name
            entity_id: UUID of created entity
            source_file: Path to seed file (optional)
            seeded_by: User/context identifier (optional)

        Returns:
            Created SeedRegistry entry
        """
        entry = cls(
            seed_key=seed_key,
            entity_type=entity_type,
            entity_id=entity_id,
            source_file=source_file,
            seeded_by=seeded_by,
        )
        db.add(entry)
        await db.flush()
        return entry

    @classmethod
    async def unregister(cls, db: AsyncSession, seed_key: str) -> bool:
        """Remove a seed_key from registry.

        Args:
            db: Database session
            seed_key: The seed key to remove

        Returns:
            True if entry was deleted, False if not found
        """
        result = await db.execute(select(cls).where(cls.seed_key == seed_key))
        entry = result.scalar_one_or_none()
        if entry:
            await db.delete(entry)
            await db.flush()
            return True
        return False

    @classmethod
    async def clear_source(cls, db: AsyncSession, source_file: str) -> int:
        """Clear all registry entries from a specific source file.

        Args:
            db: Database session
            source_file: Path to seed file

        Returns:
            Number of entries deleted
        """
        result = await db.execute(select(cls).where(cls.source_file == source_file))
        entries = result.scalars().all()
        count = len(entries)
        for entry in entries:
            await db.delete(entry)
        await db.flush()
        return count

    @classmethod
    async def get_by_source(
        cls, db: AsyncSession, source_file: str
    ) -> list["SeedRegistry"]:
        """Get all registry entries from a source file.

        Args:
            db: Database session
            source_file: Path to seed file

        Returns:
            List of registry entries
        """
        result = await db.execute(select(cls).where(cls.source_file == source_file))
        return list(result.scalars().all())

    @classmethod
    async def get_by_type(
        cls, db: AsyncSession, entity_type: str
    ) -> list["SeedRegistry"]:
        """Get all registry entries for an entity type.

        Args:
            db: Database session
            entity_type: Model class name

        Returns:
            List of registry entries
        """
        result = await db.execute(select(cls).where(cls.entity_type == entity_type))
        return list(result.scalars().all())

    @classmethod
    async def reverse_lookup(
        cls, db: AsyncSession, entity_type: str, entity_id: UUID
    ) -> str | None:
        """Find seed_key for an existing entity.

        Args:
            db: Database session
            entity_type: Model class name
            entity_id: Entity UUID

        Returns:
            seed_key if found, None otherwise
        """
        result = await db.execute(
            select(cls.seed_key).where(
                cls.entity_type == entity_type,
                cls.entity_id == entity_id,
            )
        )
        return result.scalar_one_or_none()
