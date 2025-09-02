"""RelationalPattern for many-to-many relationships and associations.

RelationalPattern provides base functionality for entities that represent
relationships between other entities, including user favorites, assignments,
memberships, and connections with metadata.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    String,
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class RelationalPattern(BasePattern):
    """Pattern for many-to-many relationships and association entities.

    RelationalPattern extends BasePattern to provide functionality for:
    - Generic entity relationships with type tracking
    - Relationship metadata storage in JSON (max 10KB)
    - Lifecycle management with start/end dates
    - Bidirectional query support
    - Composite unique constraints on relationship tuples

    Example:
        >>> relationship = RelationalPattern(
        ...     entity_a_type="User",
        ...     entity_a_id=user_id,
        ...     entity_b_type="Project",
        ...     entity_b_id=project_id,
        ...     relationship_type="member",
        ...     metadata={"role": "admin", "permissions": ["read", "write"]}
        ... )
        >>> # Reference number: "REL-2024-ABC123"

        >>> # Query relations for an entity
        >>> user_relations = await RelationalPattern.get_relations_for_entity(
        ...     db, user_id, "User"
        ... )
    """

    __abstract__ = True  # RelationalPattern is meant to be inherited, not used directly

    # Field length constants
    MAX_ENTITY_TYPE_LENGTH = 100
    MAX_RELATIONSHIP_TYPE_LENGTH = 100
    MAX_REFERENCE_LENGTH = 50
    MAX_METADATA_SIZE = 10240  # 10KB limit for metadata JSON

    # Table constraints should be defined in concrete implementations
    # since this is now an abstract pattern

    # Pattern configuration
    class Pattern:
        """Configuration for RelationalPattern."""

        entity = "relation"
        reference_prefix = "REL"
        track_changes = True
        change_retention = "730d"  # Longer retention for audit trails

    # Reference number for tracking
    reference_number: Mapped[str] = mapped_column(
        String(MAX_REFERENCE_LENGTH),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique reference number",
    )

    # Entity A fields
    entity_a_type: Mapped[str] = mapped_column(
        String(MAX_ENTITY_TYPE_LENGTH),
        nullable=False,
        comment="Type of entity A (e.g., 'User')",
    )

    entity_a_id: Mapped[UUID] = mapped_column(nullable=False, comment="ID of entity A")

    # Entity B fields
    entity_b_type: Mapped[str] = mapped_column(
        String(MAX_ENTITY_TYPE_LENGTH),
        nullable=False,
        comment="Type of entity B (e.g., 'Project')",
    )

    entity_b_id: Mapped[UUID] = mapped_column(nullable=False, comment="ID of entity B")

    # Relationship fields
    relationship_type: Mapped[str] = mapped_column(
        String(MAX_RELATIONSHIP_TYPE_LENGTH),
        nullable=False,
        comment="Type of relationship (e.g., 'member', 'owner', 'follows')",
    )

    relationship_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="Relationship-specific metadata (max 10KB)",
    )

    # Lifecycle fields
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        index=True,
        comment="Whether relationship is active",
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        nullable=False,
        comment="When relationship started",
    )

    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, comment="When relationship ended"
    )

    def __init__(self, **kwargs: Any) -> None:
        """Initialize RelationalPattern with validation.

        Args:
            **kwargs: Field values for the relationship

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # Validate required fields
        required_fields = [
            "entity_a_type",
            "entity_a_id",
            "entity_b_type",
            "entity_b_id",
        ]
        for field in required_fields:
            if field not in kwargs:
                raise ValueError(f"{field} is required")

        # Prevent self-relationships
        if (
            kwargs["entity_a_type"] == kwargs["entity_b_type"]
            and kwargs["entity_a_id"] == kwargs["entity_b_id"]
        ):
            raise ValueError("Cannot create self-relationship")

        # Validate relationship_type length
        if (
            kwargs.get("relationship_type")
            and len(kwargs["relationship_type"]) > self.MAX_RELATIONSHIP_TYPE_LENGTH
        ):
            raise ValueError(
                f"relationship_type exceeds maximum length of {self.MAX_RELATIONSHIP_TYPE_LENGTH}"
            )

        # Validate lifecycle dates more clearly
        started_at = kwargs.get("started_at", datetime.now(UTC))
        if kwargs.get("ended_at") and kwargs["ended_at"] <= started_at:
            raise ValueError("ended_at must be after started_at")

        # Reference number will be generated via ensure_reference_number(db)

        # Handle metadata vs relationship_metadata
        # Support both names for backward compatibility
        if "metadata" in kwargs:
            kwargs["relationship_metadata"] = kwargs.pop("metadata")
        elif "relationship_metadata" not in kwargs:
            kwargs["relationship_metadata"] = {}

        # Validate metadata size to prevent DoS
        import json

        metadata_str = json.dumps(kwargs["relationship_metadata"])
        if len(metadata_str) > self.MAX_METADATA_SIZE:
            raise ValueError(
                f"Metadata exceeds maximum size of {self.MAX_METADATA_SIZE} bytes"
            )

        if "is_active" not in kwargs:
            kwargs["is_active"] = True

        if "started_at" not in kwargs:
            kwargs["started_at"] = datetime.now(UTC)

        super().__init__(**kwargs)

    async def _generate_reference_number(self, session: Any) -> str:
        """Generate a reference number using DB-backed sequence (BE-65)."""
        pattern_config = getattr(self.__class__, "Pattern", None)
        prefix = (
            getattr(pattern_config, "reference_prefix", "REL")
            if pattern_config
            else "REL"
        )
        reset = (
            getattr(pattern_config, "sequence_period", "yearly")
            if pattern_config
            else "yearly"
        )

        now = datetime.now(UTC)
        if reset == "yearly":
            period = f"{now.year}"
        elif reset == "monthly":
            period = f"{now.year}-{now.month:02d}"
        elif reset == "daily":
            period = f"{now.year}-{now.month:02d}-{now.day:02d}"
        elif reset in ("never", "none"):
            period = ""
        else:
            period = f"{now.year}"

        from pattern_stack.atoms.patterns.sequences import (
            format_sequence_number,
            get_next_sequence,
        )

        seq = await get_next_sequence(session, prefix, period)
        return format_sequence_number(prefix, period, seq)

    def validate(self) -> None:
        """Validate the relational pattern instance.

        Performs validation including:
        - Self-relationship prevention
        - Lifecycle date validation

        Raises:
            ValueError: If validation fails
        """
        # Check for self-relationship
        if (
            self.entity_a_type == self.entity_b_type
            and self.entity_a_id == self.entity_b_id
        ):
            raise ValueError("Cannot create self-relationship")

        # Validate lifecycle dates
        if self.ended_at and self.started_at and self.ended_at <= self.started_at:
            raise ValueError("ended_at must be after started_at")

    @classmethod
    async def get_relations_for_entity(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list["RelationalPattern"]:
        """Get all relations for a given entity.

        Finds relationships where the entity appears in either position A or B.
        Uses a single optimized query with OR condition.

        Args:
            db: Database session
            entity_id: ID of the entity
            entity_type: Type of the entity

        Returns:
            List of all relationships involving the entity
        """
        # Single query with OR condition for better performance
        query = select(cls).where(
            or_(
                (cls.entity_a_type == entity_type) & (cls.entity_a_id == entity_id),
                (cls.entity_b_type == entity_type) & (cls.entity_b_id == entity_id),
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @classmethod
    async def get_active_relations(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list["RelationalPattern"]:
        """Get only active relations for a given entity.

        Args:
            db: Database session
            entity_id: ID of the entity
            entity_type: Type of the entity

        Returns:
            List of active relationships involving the entity
        """
        # Get all relations
        all_relations = await cls.get_relations_for_entity(db, entity_id, entity_type)

        # Filter for active only
        return [rel for rel in all_relations if rel.is_active]
