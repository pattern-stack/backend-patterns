"""RelationalPattern for many-to-many relationships and associations.

RelationalPattern provides base functionality for entities that represent
relationships between other entities, including user favorites, assignments,
memberships, and connections with metadata.

Note: Type information for this module is provided in the corresponding
relational.pyi stub file for better type checking support via PEP 681.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    or_,
    select,
)
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin


class RelationalPattern(ReferenceNumberMixin, BasePattern):
    """Pattern for many-to-many relationships and association entities.

    RelationalPattern extends BasePattern to provide functionality for:
    - Generic entity relationships with type tracking
    - Relationship metadata storage in JSON (max 10KB)
    - Lifecycle management with start/end dates
    - Bidirectional query support
    - Composite unique constraints on relationship tuples
    - Entity aliases for domain-friendly property access

    Entity Aliases:
        Define ``entity_a_alias`` and/or ``entity_b_alias`` in the Pattern
        inner class to auto-generate domain-friendly properties and __init__
        kwargs. Optional ``entity_a_default_type``, ``entity_b_default_type``,
        and ``default_relationship_type`` provide defaults for __init__.

        >>> class Membership(RelationalPattern):
        ...     __tablename__ = "memberships"
        ...     class Pattern:
        ...         entity = "membership"
        ...         reference_prefix = "MEM"
        ...         entity_a_alias = "user"
        ...         entity_b_alias = "team"
        ...         entity_a_default_type = "user"
        ...         entity_b_default_type = "team"
        ...         default_relationship_type = "member"
        ...
        >>> m = Membership(user_id=uid, team_id=tid)
        >>> m.user_id == m.entity_a_id  # True
        >>> m.team_type == m.entity_b_type  # True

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

    # Entity A fields
    entity_a_type: str = Field(
        str,
        max_length=MAX_ENTITY_TYPE_LENGTH,
        required=True,
        description="Type of entity A (e.g., 'User')",
    )

    entity_a_id: UUID = Field(UUID, required=True, description="ID of entity A")

    # Entity B fields
    entity_b_type: str = Field(
        str,
        max_length=MAX_ENTITY_TYPE_LENGTH,
        required=True,
        description="Type of entity B (e.g., 'Project')",
    )

    entity_b_id: UUID = Field(UUID, required=True, description="ID of entity B")

    # Relationship fields
    relationship_type: str = Field(
        str,
        max_length=MAX_RELATIONSHIP_TYPE_LENGTH,
        required=True,
        description="Type of relationship (e.g., 'member', 'owner', 'follows')",
    )

    relationship_metadata: dict = Field(
        dict,
        default=dict,
        required=True,
        description="Relationship-specific metadata (max 10KB)",
    )

    # Lifecycle fields
    is_active: bool = Field(
        bool,
        default=True,
        required=True,
        index=True,
        description="Whether relationship is active",
    )

    started_at: datetime = Field(
        datetime,
        default=lambda: datetime.now(UTC),
        required=True,
        description="When relationship started",
    )

    ended_at: datetime | None = Field(
        datetime, nullable=True, description="When relationship ended"
    )

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Process entity aliases after standard pattern initialization."""
        super().__init_subclass__(**kwargs)
        cls._setup_entity_aliases()

    @classmethod
    def _setup_entity_aliases(cls) -> None:
        """Generate alias properties from Pattern.entity_a_alias / entity_b_alias.

        For each alias, creates read-only ``{alias}_id`` and ``{alias}_type``
        properties mapped to the underlying ``entity_{side}_id`` /
        ``entity_{side}_type`` columns.  Also builds ``_entity_alias_map``
        used by ``__init__`` for kwarg translation.

        Explicitly defined properties on the subclass are never overridden.
        """
        if not hasattr(cls, "Pattern"):
            return

        pattern = cls.Pattern
        alias_map: dict[str, str] = {}

        for side in ("a", "b"):
            alias: str | None = getattr(pattern, f"entity_{side}_alias", None)
            if not alias:
                continue

            id_prop = f"{alias}_id"
            type_prop = f"{alias}_type"
            entity_id_attr = f"entity_{side}_id"
            entity_type_attr = f"entity_{side}_type"

            # Store mapping for __init__ kwarg translation
            alias_map[id_prop] = entity_id_attr
            alias_map[type_prop] = entity_type_attr

            # Generate properties only if not explicitly defined on this class
            if id_prop not in cls.__dict__:
                setattr(
                    cls,
                    id_prop,
                    property(lambda self, _a=entity_id_attr: getattr(self, _a)),
                )
            if type_prop not in cls.__dict__:
                setattr(
                    cls,
                    type_prop,
                    property(lambda self, _a=entity_type_attr: getattr(self, _a)),
                )

        if alias_map:
            cls._entity_alias_map = alias_map

    def __init__(self, **kwargs: Any) -> None:
        """Initialize RelationalPattern with validation.

        Accepts alias kwargs (e.g. ``user_id``) when ``entity_a_alias`` is
        configured, and applies default entity types / relationship type from
        the Pattern inner class before standard validation.

        Args:
            **kwargs: Field values for the relationship

        Raises:
            ValueError: If required fields are missing or invalid
        """
        # 1. Translate alias kwargs (e.g. user_id → entity_a_id)
        alias_map: dict[str, str] | None = getattr(
            self.__class__, "_entity_alias_map", None
        )
        if alias_map:
            for alias_name, entity_name in alias_map.items():
                if alias_name in kwargs:
                    kwargs[entity_name] = kwargs.pop(alias_name)

        # 2. Apply default entity types / relationship type from Pattern
        pattern = getattr(self.__class__, "Pattern", None)
        if pattern:
            for side in ("a", "b"):
                default_type: str | None = getattr(
                    pattern, f"entity_{side}_default_type", None
                )
                if default_type and f"entity_{side}_type" not in kwargs:
                    kwargs[f"entity_{side}_type"] = default_type

            default_rel: str | None = getattr(
                pattern, "default_relationship_type", None
            )
            if default_rel and "relationship_type" not in kwargs:
                kwargs["relationship_type"] = default_rel

        # 3. Validate required fields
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
