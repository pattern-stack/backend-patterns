from datetime import datetime
from typing import Any, ClassVar
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin

class RelationalPattern(ReferenceNumberMixin, BasePattern):
    __abstract__: bool

    # Field length constants
    MAX_ENTITY_TYPE_LENGTH: ClassVar[int]
    MAX_RELATIONSHIP_TYPE_LENGTH: ClassVar[int]
    MAX_REFERENCE_LENGTH: ClassVar[int]
    MAX_METADATA_SIZE: ClassVar[int]

    class Pattern:
        entity: str
        reference_prefix: str
        track_changes: bool
        change_retention: str
        # Entity alias configuration
        entity_a_alias: str
        entity_b_alias: str
        entity_a_default_type: str
        entity_b_default_type: str
        default_relationship_type: str

    # Entity A fields
    entity_a_type: str
    entity_a_id: UUID

    # Entity B fields
    entity_b_type: str
    entity_b_id: UUID

    # Relationship fields
    relationship_type: str
    relationship_metadata: dict[str, Any]

    # Lifecycle fields
    is_active: bool
    started_at: datetime
    ended_at: datetime | None

    # Alias support (populated by _setup_entity_aliases)
    _entity_alias_map: ClassVar[dict[str, str]]

    def __init__(self, **kwargs: Any) -> None: ...
    def validate(self) -> None: ...
    @classmethod
    def _setup_entity_aliases(cls) -> None: ...
    @classmethod
    async def get_relations_for_entity(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list[RelationalPattern]: ...
    @classmethod
    async def get_active_relations(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list[RelationalPattern]: ...
