from typing import Any, ClassVar, Generic, Literal, TypeAlias, TypeVar, overload

from sqlalchemy import Column
from sqlalchemy.orm.attributes import InstrumentedAttribute

from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    NonAdditiveDimensionConfig,
    TimeGranularity,
)

# Field implements the descriptor protocol to provide type-safe access.
# At runtime, Field instances are transformed to SQLAlchemy Column objects
# during __init_subclass__, but for type checking we treat them as descriptors
# that return the specified type when accessed.

_T = TypeVar("_T")

# UI Metadata Types - Display-focused types for field rendering
# Canonical UIType - 19 display-focused types
UIType: TypeAlias = Literal[
    # Text
    "text",  # Plain text display
    "password",  # Masked text (●●●●●)
    # Numbers
    "number",  # Numeric display with formatting
    "money",  # Currency display (format: {currency, decimals})
    "percent",  # Percentage display (0.45 → "45%")
    # Dates
    "date",  # Date only
    "datetime",  # Date + time
    # Links (clickable)
    "email",  # mailto: link
    "url",  # External link
    "phone",  # tel: link
    # Boolean
    "boolean",  # Checkbox/Yes/No display
    # Visual chips/badges
    "badge",  # Colored chip (hash-based color)
    "status",  # Semantic chip (format: {statusColors})
    # References (entity links)
    "entity",  # Icon + name, clickable to detail
    "user",  # Avatar + name
    # Special displays
    "json",  # Pretty-printed JSON
    "image",  # Image thumbnail
    "rating",  # Star rating display
    "color",  # Color swatch
    "file",  # File icon + name + size
]

UIImportance: TypeAlias = Literal["primary", "secondary", "tertiary"]

class Field(Generic[_T]):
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
    # UI metadata attributes
    ui_label: str | None
    ui_type: UIType | None
    ui_importance: UIImportance
    ui_group: str | None
    ui_sortable: bool | None
    ui_filterable: bool | None
    ui_format: dict[str, Any] | None
    ui_visible: bool
    ui_help: str | None
    ui_placeholder: str | None
    ui_reference: dict[str, str] | None
    # Sync metadata
    sync_exclude: bool
    owner_only: bool
    # Semantic layer attributes
    measure: bool
    agg: AggregationType | None
    agg_time_dimension: str | None
    non_additive_dimension: NonAdditiveDimensionConfig | None
    dimension: bool
    dimension_type: DimensionType | None
    time_granularity: TimeGranularity | None
    is_partition: bool
    entity: bool
    entity_type: EntityType | None
    entity_role: str | None
    semantic_expr: str | None
    semantic_label: str | None

    def __init__(
        self: Field[_T],
        field_type: type[_T],
        *,
        required: bool = False,
        nullable: bool | None = None,
        unique: bool = False,
        index: bool = False,
        default: _T | None = None,
        server_default: Any = None,
        onupdate: Any = None,
        foreign_key: str | None = None,
        min: float | None = None,
        max: float | None = None,
        min_length: int | None = None,
        max_length: int | None = None,
        choices: list[_T] | None = None,
        description: str | None = None,
        ui_label: str | None = None,
        ui_type: UIType | None = None,
        ui_importance: UIImportance = "tertiary",
        ui_group: str | None = None,
        ui_sortable: bool | None = None,
        ui_filterable: bool | None = None,
        ui_format: dict[str, Any] | None = None,
        ui_visible: bool = True,
        ui_help: str | None = None,
        ui_placeholder: str | None = None,
        ui_reference: dict[str, str] | None = None,
        sync_exclude: bool = False,
        owner_only: bool = False,
        # Semantic Layer: Measure configuration
        measure: bool = False,
        agg: AggregationType | str | None = None,
        agg_time_dimension: str | None = None,
        non_additive_dimension: NonAdditiveDimensionConfig | str | None = None,
        # Semantic Layer: Dimension configuration
        dimension: bool = False,
        dimension_type: DimensionType | str | None = None,
        time_granularity: TimeGranularity | str | None = None,
        is_partition: bool = False,
        # Semantic Layer: Entity configuration
        entity: bool = False,
        entity_type: EntityType | str | None = None,
        entity_role: str | None = None,
        # Semantic Layer: Common
        semantic_expr: str | None = None,
        semantic_label: str | None = None,
    ) -> None: ...
    def to_column(self, name: str) -> Column[Any]: ...
    def __set_name__(self, owner: type, name: str) -> None: ...

    # Descriptor protocol implementation
    # When accessed on the class, return InstrumentedAttribute for SQLAlchemy queries
    @overload
    def __get__(self, obj: None, objtype: type) -> InstrumentedAttribute[_T]: ...
    @overload
    def __get__(self, obj: object, objtype: type) -> _T: ...
    def __set__(self, obj: object, value: _T) -> None: ...
    def __delete__(self, obj: object) -> None: ...
