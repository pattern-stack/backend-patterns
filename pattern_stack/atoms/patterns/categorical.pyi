from typing import Any, ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.mixins import ReferenceNumberMixin

class CategoricalPattern(ReferenceNumberMixin, BasePattern):
    __abstract__: bool

    # Field length constants
    MAX_NAME_LENGTH: ClassVar[int]
    MAX_SLUG_LENGTH: ClassVar[int]
    MAX_DESCRIPTION_LENGTH: ClassVar[int]
    MAX_COLOR_LENGTH: ClassVar[int]
    MAX_ICON_LENGTH: ClassVar[int]
    MAX_REFERENCE_LENGTH: ClassVar[int]

    class Pattern:
        entity: str = ...
        reference_prefix: str = ...
        track_changes: bool = ...
        change_retention: str = ...
        track_changes_exclude: ClassVar[list[str]] = ...

    # Core classification fields
    name: str
    slug: str
    description: str | None

    # Display fields
    color: str | None
    icon: str | None

    # Management fields
    is_active: bool
    sort_order: int

    def __init__(self, **kwargs: Any) -> None: ...
    def _generate_slug(self, text: str) -> str: ...
    def _is_valid_hex_color(self, color: str) -> bool: ...
    def validate(self) -> None: ...
    async def validate_unique_slug(self, db: AsyncSession) -> None: ...
