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
        entity: str = ...
        reference_prefix: str = ...
        track_changes: bool = ...
        change_retention: str = ...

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

    def __init__(self, **kwargs: Any) -> None: ...
    def validate(self) -> None: ...
    @classmethod
    async def get_relations_for_entity(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list[RelationalPattern]: ...
    @classmethod
    async def get_active_relations(
        cls, db: AsyncSession, entity_id: UUID, entity_type: str
    ) -> list[RelationalPattern]: ...
