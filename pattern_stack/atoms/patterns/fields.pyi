from typing import Any, ClassVar, Generic, TypeVar, overload

from sqlalchemy import Column

# Field implements the descriptor protocol to provide type-safe access.
# At runtime, Field instances are transformed to SQLAlchemy Column objects
# during __init_subclass__, but for type checking we treat them as descriptors
# that return the specified type when accessed.

T = TypeVar("T")

class Field(Generic[T]):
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

    @overload
    def __init__(
        self: Field[T],
        field_type: type[T],
        *,
        required: bool = False,
        nullable: bool | None = None,
        unique: bool = False,
        index: bool = False,
        default: T | None = None,
        server_default: Any = None,
        onupdate: Any = None,
        foreign_key: str | None = None,
        min: float | None = None,
        max: float | None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        choices: list[T] | None = None,
        description: str | None = None,
    ) -> None: ...
    
    def to_column(self, name: str) -> Column[Any]: ...
    def __set_name__(self, owner: type, name: str) -> None: ...
    
    # Descriptor protocol implementation
    @overload
    def __get__(self, obj: None, objtype: type) -> Field[T]: ...
    @overload
    def __get__(self, obj: object, objtype: type) -> T: ...
    
    def __set__(self, obj: object, value: T) -> None: ...
    def __delete__(self, obj: object) -> None: ...
