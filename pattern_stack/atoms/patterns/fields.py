"""Field abstraction for Pattern Stack models.

Provides a high-level Field API that transforms into SQLAlchemy columns
during model class creation, enabling progressive enhancement from simple
to complex field definitions.

Note: Type information for this module is provided in the corresponding
fields.pyi stub file for better type checking support via PEP 681.
"""

from decimal import Decimal
from typing import TYPE_CHECKING, Any, ClassVar, Literal
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811
from sqlalchemy.ext.mutable import MutableDict, MutableList

from pattern_stack.atoms.semantic.types import (
    AggregationType,
    DimensionType,
    EntityType,
    NonAdditiveDimensionConfig,
    TimeGranularity,
)

if TYPE_CHECKING:
    from sqlalchemy.sql.sqltypes import TypeEngine

    from pattern_stack.atoms.metadata.schemas import UIType
else:
    # Runtime Literal that matches UIType enum values
    # Canonical UIType - 19 display-focused types
    UIType = Literal[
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

UIImportance = Literal[
    "primary",  # Primary/required business field
    "secondary",  # Supporting information
    "tertiary",  # Optional/metadata field
]


class Field:
    """High-level field abstraction that transforms into SQLAlchemy columns.

    This allows developers to start with simple field definitions and
    progressively enhance them with more complex constraints as needed.

    Examples:
        >>> # Simple field definition
        >>> name = Field(str, required=True)

        >>> # With validation
        >>> age = Field(int, min=0, max=150)

        >>> # With database constraints
        >>> email = Field(str, unique=True, max_length=255)
    """

    # Type mapping from Python types to SQLAlchemy types
    # Note: dict and list use MutableDict/MutableList to enable SQLAlchemy
    # mutation tracking for in-place modifications (e.g., dict[key] = value)
    TYPE_MAP: ClassVar[dict[type, type]] = {
        str: String,
        int: Integer,
        bool: Boolean,
        float: Numeric,
        bytes: LargeBinary,  # Binary data storage (e.g., encrypted configs)
        Decimal: Numeric,
        UUID: PostgresUUID,
        dict: JSON,  # Wrapped with MutableDict in to_column()
        list: JSON,  # Wrapped with MutableList in to_column()
    }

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
        ui_label: str | None = None,
        ui_type: UIType | str | None = None,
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
    ):
        """Initialize a Field with configuration.

        Args:
            field_type: Python type for the field
            required: Whether the field is required (sets nullable=False)
            nullable: Explicit nullable setting (overrides required)
            unique: Whether the field must be unique
            index: Whether to create an index on this field
            default: Default value for the field (Python-side)
            server_default: Server-side default (SQL expression or text)
            onupdate: Value to set on update (callable or SQL expression)
            foreign_key: Foreign key constraint (e.g., "users.id")
            min: Minimum value (for numeric types)
            max: Maximum value (for numeric types)
            min_length: Minimum length (for string types)
            max_length: Maximum length (for string types)
            choices: List of valid choices for the field
            description: Field description for documentation
            ui_label: Display label for the field (business domain name)
            ui_type: Semantic UI type (text, money, date, etc.)
            ui_importance: Business importance (primary/secondary/tertiary)
            ui_group: Business grouping for organization
            ui_sortable: Whether field is sortable (auto-detected from index if not set)
            ui_filterable: Whether field is filterable (auto-detected from index if not set)
            ui_format: Semantic format hints (e.g., {"currency": "USD", "decimals": 2})
            ui_visible: Whether field is visible in UI (default: True)
            ui_help: Help text for the field (auto-detected from description if not set)
            ui_placeholder: Placeholder text for input fields
            ui_reference: FK resolution info for entity/user types.
                Dict with "entity" (required) and "display_field" (optional, defaults to "name").
                Example: {"entity": "categories", "display_field": "name"}
            sync_exclude: Never sync this field to client (local-only data)
            owner_only: Only sync to record owner (Phase 2 enforcement)

            Semantic Layer - Measure Configuration:
            measure: Mark this field as a measure (aggregatable metric input)
            agg: Aggregation type (sum, count, avg, min, max, etc.)
            agg_time_dimension: Time dimension to use for aggregation
            non_additive_dimension: Dimension where this measure can't be summed
                (e.g., inventory balances can't be summed across time)

            Semantic Layer - Dimension Configuration:
            dimension: Mark this field as a dimension (grouping/filtering attribute)
            dimension_type: CATEGORICAL or TIME (auto-detected from field_type if not set)
            time_granularity: For TIME dimensions, the base granularity (day, week, etc.)
            is_partition: Mark as a partition dimension for query optimization

            Semantic Layer - Entity Configuration:
            entity: Mark this field as an entity (join key or grain marker)
            entity_type: PRIMARY, UNIQUE, FOREIGN, or NATURAL
            entity_role: Optional role qualifier (e.g., "manager", "parent")

            Semantic Layer - Common:
            semantic_expr: SQL expression override for the field in semantic layer
            semantic_label: Human-readable label for semantic layer (defaults to ui_label)
        """
        self.field_type = field_type
        self.required = required
        self.nullable = nullable if nullable is not None else not required
        self.unique = unique
        self.index = index

        # Auto-wrap mutable defaults (list, dict, set) to avoid shared state
        # Users can write: Field(list, default=[]) and we make it safe
        if default is not None and not callable(default):
            if isinstance(default, (list, dict, set)):
                # Wrap mutable defaults in lambda to create new instance each time
                self.default = lambda: default.copy()
            else:
                self.default = default
        else:
            self.default = default

        self.server_default = server_default
        self.onupdate = onupdate
        self.foreign_key = foreign_key
        self.min = min
        self.max = max
        self.min_length = min_length
        self.max_length = max_length
        self.choices = choices
        self.description = description

        # Store UI metadata with auto-detection
        self.ui_label = ui_label
        self.ui_type = ui_type
        self.ui_importance = ui_importance
        self.ui_group = ui_group

        # Store original values before auto-detection (for Column.info persistence)
        self._ui_sortable_explicit = ui_sortable
        self._ui_filterable_explicit = ui_filterable
        self._ui_help_explicit = ui_help

        # Auto-detect ui_sortable from index if not explicitly set
        self.ui_sortable = ui_sortable if ui_sortable is not None else index

        # Auto-detect ui_filterable from index if not explicitly set
        self.ui_filterable = ui_filterable if ui_filterable is not None else index

        # Handle ui_format (auto-wrap mutable default like we do for default)
        self.ui_format: dict[str, Any] | None
        if ui_format is not None:
            # Create a copy to avoid shared state between field instances
            self.ui_format = (
                ui_format.copy() if isinstance(ui_format, dict) else ui_format
            )
        else:
            self.ui_format = None

        self.ui_visible = ui_visible

        # Auto-detect ui_help from description if not explicitly set
        self.ui_help = ui_help if ui_help is not None else description

        self.ui_placeholder = ui_placeholder

        # Store ui_reference (for entity/user FK fields)
        if ui_reference is not None and (
            not isinstance(ui_reference, dict) or "entity" not in ui_reference
        ):
            raise ValueError(
                "ui_reference must be a dict with 'entity' key, e.g., "
                '{"entity": "categories", "display_field": "name"}'
            )
        self.ui_reference = ui_reference

        # Store sync metadata
        self.sync_exclude = sync_exclude
        self.owner_only = owner_only

        # Store semantic layer metadata
        # Normalize string enum values to enum instances
        self.measure = measure
        self.agg = AggregationType(agg) if isinstance(agg, str) else agg
        self.agg_time_dimension = agg_time_dimension
        # Handle non_additive_dimension - can be string (dimension name) or full config
        if isinstance(non_additive_dimension, str):
            self.non_additive_dimension: NonAdditiveDimensionConfig | None = {
                "name": non_additive_dimension
            }
        else:
            self.non_additive_dimension = non_additive_dimension

        self.dimension = dimension
        self.dimension_type = (
            DimensionType(dimension_type)
            if isinstance(dimension_type, str)
            else dimension_type
        )
        self.time_granularity = (
            TimeGranularity(time_granularity)
            if isinstance(time_granularity, str)
            else time_granularity
        )
        self.is_partition = is_partition

        self.entity = entity
        self.entity_type = (
            EntityType(entity_type) if isinstance(entity_type, str) else entity_type
        )
        self.entity_role = entity_role

        self.semantic_expr = semantic_expr
        self.semantic_label = semantic_label

        # Auto-detect dimension_type from field_type if dimension=True but type not set
        if self.dimension and self.dimension_type is None:
            from datetime import date, datetime

            if self.field_type in (date, datetime):
                self.dimension_type = DimensionType.TIME
            else:
                self.dimension_type = DimensionType.CATEGORICAL

        # Validation: measure requires agg
        if self.measure and self.agg is None:
            raise ValueError(
                "Field with measure=True must specify an aggregation type (agg=...)"
            )

        # Validation: entity with foreign_key should default to FOREIGN type
        # Don't auto-set PRIMARY - let manifest builder handle that
        if self.entity and self.entity_type is None and self.foreign_key:
            self.entity_type = EntityType.FOREIGN

    def to_column(self, name: str) -> Column[Any]:
        """Transform this Field into a SQLAlchemy Column.

        Args:
            name: The name of the column

        Returns:
            SQLAlchemy Column with appropriate type and constraints
        """
        # Determine SQLAlchemy type
        column_type: TypeEngine[Any]
        if self.field_type in self.TYPE_MAP:
            if self.field_type is str:
                column_type = String(self.max_length) if self.max_length else Text()
            elif self.field_type == Decimal:
                # Default precision for money/decimal fields
                column_type = Numeric(10, 2)
            elif self.field_type == UUID:
                column_type = PostgresUUID(as_uuid=True)
            elif self.field_type is dict:
                # Use MutableDict to enable SQLAlchemy mutation tracking
                # Without this, in-place dict mutations (dict[key] = value) are not
                # detected by SQLAlchemy and won't be persisted on commit
                column_type = MutableDict.as_mutable(JSON)
            elif self.field_type is list:
                # Use MutableList to enable SQLAlchemy mutation tracking
                # Without this, in-place list mutations (list.append()) are not
                # detected by SQLAlchemy and won't be persisted on commit
                column_type = MutableList.as_mutable(JSON)
            else:
                column_type = self.TYPE_MAP[self.field_type]()
        else:
            # Try to use the type directly (for Date, DateTime, etc.)
            from datetime import date, datetime

            if self.field_type == date:
                column_type = Date()
            elif self.field_type == datetime:
                column_type = DateTime(timezone=True)
            else:
                # Fallback to String for unknown types
                column_type = String()

        # Build constraints list
        constraints = []

        # Add check constraints for min/max using text-based SQL with proper escaping
        # We use text SQL here because SQLAlchemy doesn't support column expressions
        # in CheckConstraint during table creation
        if self.min is not None and self.max is not None:
            # Use repr() for safe value representation
            constraints.append(
                CheckConstraint(
                    text(f"{name} >= :min AND {name} <= :max").bindparams(
                        min=self.min, max=self.max
                    )
                )
            )
        elif self.min is not None:
            constraints.append(
                CheckConstraint(text(f"{name} >= :min").bindparams(min=self.min))
            )
        elif self.max is not None:
            constraints.append(
                CheckConstraint(text(f"{name} <= :max").bindparams(max=self.max))
            )

        # Add length constraints for strings using parameterized SQL
        if self.min_length is not None:
            constraints.append(
                CheckConstraint(
                    text(f"LENGTH({name}) >= :min_len").bindparams(
                        min_len=self.min_length
                    )
                )
            )

        # Add choices constraint using parameterized IN clause
        if self.choices:
            # Create placeholder for each choice
            placeholders = ", ".join(f":choice_{i}" for i in range(len(self.choices)))
            params = {f"choice_{i}": c for i, c in enumerate(self.choices)}
            constraints.append(
                CheckConstraint(
                    text(f"{name} IN ({placeholders})").bindparams(**params)
                )
            )

        # Build the column arguments list
        column_args = [name, column_type, *constraints]

        # Add ForeignKey if specified
        if self.foreign_key:
            column_args.append(ForeignKey(self.foreign_key))

        # Build keyword arguments
        column_kwargs = {
            "nullable": self.nullable,
            "unique": self.unique,
            "index": self.index,
            "comment": self.description,
        }

        # Build ui_metadata dict with non-None/non-default values
        # Only include explicitly set values, not auto-detected ones
        ui_metadata: dict[str, Any] = {}
        if self.ui_label is not None:
            ui_metadata["ui_label"] = self.ui_label
        if self.ui_type is not None:
            ui_metadata["ui_type"] = self.ui_type
        if self.ui_importance is not None and self.ui_importance != "tertiary":
            ui_metadata["ui_importance"] = self.ui_importance
        if self.ui_group is not None:
            ui_metadata["ui_group"] = self.ui_group
        # Only store sortable/filterable if explicitly set (not auto-detected)
        if self._ui_sortable_explicit is not None:
            ui_metadata["ui_sortable"] = self.ui_sortable
        if self._ui_filterable_explicit is not None:
            ui_metadata["ui_filterable"] = self.ui_filterable
        if self.ui_format is not None:
            ui_metadata["ui_format"] = self.ui_format
        if not self.ui_visible:  # Only store if False (True is default)
            ui_metadata["ui_visible"] = self.ui_visible
        # Only store help if explicitly set (not auto-detected from description)
        if self._ui_help_explicit is not None:
            ui_metadata["ui_help"] = self.ui_help
        if self.ui_placeholder is not None:
            ui_metadata["ui_placeholder"] = self.ui_placeholder
        if self.ui_reference is not None:
            ui_metadata["ui_reference"] = self.ui_reference

        # Build info dict for metadata
        info: dict[str, Any] = {}

        # Add UI metadata if present
        if ui_metadata:
            info["ui"] = ui_metadata

        # Add sync metadata if present
        if self.sync_exclude:
            info["sync"] = {"exclude": True}

        # Add RBAC metadata if present
        if self.owner_only:
            info["rbac"] = {"owner_only": True}

        # Add semantic layer metadata if present
        if self.measure or self.dimension or self.entity:
            info["semantic"] = self._build_semantic_metadata()

        # Add to column_kwargs if we have any metadata
        if info:
            column_kwargs["info"] = info

        # Add default (Python-side)
        if self.default is not None:
            column_kwargs["default"] = self.default

        # Add server_default (SQL-side)
        if self.server_default is not None:
            column_kwargs["server_default"] = self.server_default

        # Add onupdate
        if self.onupdate is not None:
            column_kwargs["onupdate"] = self.onupdate

        # Create and return the column
        return Column(*column_args, **column_kwargs)

    def _build_semantic_metadata(self) -> dict[str, Any]:
        """Build semantic layer metadata dictionary.

        Uses a compact approach to only include non-None/non-default values.
        Enum values are converted to their string representation.
        """

        def _enum_val(v: Any) -> Any:
            """Extract .value from enums, pass through others."""
            return v.value if hasattr(v, "value") else v

        # Build metadata dict, filtering out None/False values
        raw = {
            # Measure config
            "measure": self.measure or None,
            "agg": _enum_val(self.agg),
            "agg_time_dimension": self.agg_time_dimension,
            "non_additive_dimension": self.non_additive_dimension,
            # Dimension config
            "dimension": self.dimension or None,
            "dimension_type": _enum_val(self.dimension_type),
            "time_granularity": _enum_val(self.time_granularity),
            "is_partition": self.is_partition or None,
            # Entity config
            "entity": self.entity or None,
            "entity_type": _enum_val(self.entity_type),
            "entity_role": self.entity_role,
            # Common
            "expr": self.semantic_expr,
            "label": self.semantic_label,
        }

        # Filter out None values
        return {k: v for k, v in raw.items() if v is not None}

    def __set_name__(self, owner: type, name: str) -> None:
        """Store the field name when attached to a class."""
        self.name = name

    def __repr__(self) -> str:
        """Return a string representation of the Field."""
        attrs = []
        if self.required:
            attrs.append("required=True")
        if self.unique:
            attrs.append("unique=True")
        if self.index:
            attrs.append("index=True")
        if self.default is not None:
            attrs.append(f"default={self.default!r}")
        if self.foreign_key:
            attrs.append(f"foreign_key={self.foreign_key!r}")

        # Add UI metadata if present
        if self.ui_label:
            attrs.append(f"ui_label={self.ui_label!r}")
        if self.ui_type:
            attrs.append(f"ui_type={self.ui_type!r}")
        if self.ui_importance and self.ui_importance != "tertiary":
            attrs.append(f"ui_importance={self.ui_importance!r}")

        attrs_str = ", ".join(attrs)
        return f"Field({self.field_type.__name__}, {attrs_str})"
