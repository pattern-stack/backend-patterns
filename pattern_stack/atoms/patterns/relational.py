"""RelationalPattern for many-to-many relationships and associations.

RelationalPattern provides base functionality for entities that represent
relationships between other entities, including user favorites, assignments,
memberships, and connections with metadata.
"""

import uuid
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import JSON, Boolean, DateTime, Index, String, UniqueConstraint, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.base import BasePattern


class RelationalPattern(BasePattern):
    """Pattern for many-to-many relationships and association entities.

    RelationalPattern extends BasePattern to provide functionality for:
    - Generic entity relationships with type tracking
    - Relationship metadata storage in JSON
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
    """

    __tablename__ = "relations"

    # Add composite unique constraint
    __table_args__ = (
        UniqueConstraint(
            "entity_a_type",
            "entity_a_id",
            "entity_b_type",
            "entity_b_id",
            "relationship_type",
            name="uq_relationship_tuple",
        ),
        Index("ix_entity_a", "entity_a_type", "entity_a_id"),
        Index("ix_entity_b", "entity_b_type", "entity_b_id"),
        Index("ix_relationship_type", "relationship_type"),
    )

    # Pattern configuration
    class Pattern:
        """Configuration for RelationalPattern."""

        entity = "relation"
        reference_prefix = "REL"
        track_changes = True
        change_retention = "730d"  # Longer retention for audit trails

    # Reference number for tracking
    reference_number: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique reference number",
    )

    # Entity A fields
    entity_a_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Type of entity A (e.g., 'User')"
    )

    entity_a_id: Mapped[UUID] = mapped_column(nullable=False, comment="ID of entity A")

    # Entity B fields
    entity_b_type: Mapped[str] = mapped_column(
        String(100), nullable=False, comment="Type of entity B (e.g., 'Project')"
    )

    entity_b_id: Mapped[UUID] = mapped_column(nullable=False, comment="ID of entity B")

    # Relationship fields
    relationship_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Type of relationship (e.g., 'member', 'owner', 'follows')",
    )

    relationship_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=dict, nullable=False, comment="Relationship-specific metadata"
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
        if kwargs.get("relationship_type") and len(kwargs["relationship_type"]) > 100:
            raise ValueError("relationship_type exceeds maximum length of 100")

        # Validate lifecycle dates
        if (
            kwargs.get("ended_at")
            and kwargs.get("started_at")
            and kwargs["ended_at"] <= kwargs.get("started_at", datetime.now(UTC))
        ):
            raise ValueError("ended_at must be after started_at")

        # Generate reference number if not provided
        if "reference_number" not in kwargs:
            kwargs["reference_number"] = self._generate_reference_number()

        # Handle metadata vs relationship_metadata
        # Support both names for backward compatibility
        if "metadata" in kwargs:
            kwargs["relationship_metadata"] = kwargs.pop("metadata")
        elif "relationship_metadata" not in kwargs:
            kwargs["relationship_metadata"] = {}

        if "is_active" not in kwargs:
            kwargs["is_active"] = True

        if "started_at" not in kwargs:
            kwargs["started_at"] = datetime.now(UTC)

        super().__init__(**kwargs)

    def _generate_reference_number(self) -> str:
        """Generate a reference number with REL prefix.

        Returns:
            Reference number like REL-2024-ABC123
        """
        now = datetime.now(UTC)
        unique_id = uuid.uuid4().hex[:6].upper()
        return f"REL-{now.year}-{unique_id}"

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

        Args:
            db: Database session
            entity_id: ID of the entity
            entity_type: Type of the entity

        Returns:
            List of all relationships involving the entity
        """
        # Query for entity in position A
        query_a = select(cls).where(
            cls.entity_a_type == entity_type, cls.entity_a_id == entity_id
        )
        result_a = await db.execute(query_a)
        relations_a = list(result_a.scalars().all())

        # Query for entity in position B
        query_b = select(cls).where(
            cls.entity_b_type == entity_type, cls.entity_b_id == entity_id
        )
        result_b = await db.execute(query_b)
        relations_b = list(result_b.scalars().all())

        # Combine and return unique relationships
        all_relations = relations_a + relations_b
        seen = set()
        unique_relations = []
        for rel in all_relations:
            if rel.id not in seen:
                seen.add(rel.id)
                unique_relations.append(rel)

        return unique_relations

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
