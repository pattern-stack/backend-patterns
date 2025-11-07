from typing import Any, ClassVar

from sqlalchemy import Column

# Field is transformed to Column at class creation time via __init_subclass__.
# We use a simpler approach: just tell mypy that Field can be assigned to Any type.
# This isn't perfect but it's pragmatic for a metaclass-based transformation.

class Field:
    TYPE_MAP: ClassVar[dict[type, type]]
    field_type: type[Any]
    required: bool
    nullable: bool
    unique: bool
    index: bool
    default: Any
    server_default: Any
    onupdate: Any
    foreign_key: str | None
    min: float | None
    max: float | None
    min_length: int | None
    max_length: int | None
    choices: list[Any] | None
    description: str | None
    name: str

    def __init__(
        self,
        field_type: type[Any],
        *,
        required: bool = False,
        nullable: bool | None = None,
        unique: bool = False,
        index: bool = False,
        default: Any = None,
        server_default: Any = None,
        onupdate: Any = None,
        foreign_key: str | None = None,
        min: float | None = None,
        max: float | None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        choices: list[Any] | None = None,
        description: str | None = None,
    ) -> None: ...
    def to_column(self, name: str) -> Column[Any]: ...
    def __set_name__(self, owner: type, name: str) -> None: ...
    # Tell mypy that Field instances can be treated as any type
    # This is needed because __init_subclass__ transforms them before mypy sees them
    def __class_getitem__(cls, item: Any) -> Any: ...
