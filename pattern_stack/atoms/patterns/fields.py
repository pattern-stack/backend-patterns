"""Field abstraction for Pattern Stack models.

Provides a high-level Field API that transforms into SQLAlchemy columns
during model class creation, enabling progressive enhancement from simple
to complex field definitions.

Note: Type information for this module is provided in the corresponding
fields.pyi stub file for better type checking support via PEP 681.
"""

from decimal import Decimal
from typing import TYPE_CHECKING, Any, ClassVar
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
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID  # noqa: N811

if TYPE_CHECKING:
    from sqlalchemy.sql.sqltypes import TypeEngine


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
    TYPE_MAP: ClassVar[dict[type, type]] = {
        str: String,
        int: Integer,
        bool: Boolean,
        float: Numeric,
        Decimal: Numeric,
        UUID: PostgresUUID,
        dict: JSON,
        list: JSON,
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
        attrs_str = ", ".join(attrs)
        return f"Field({self.field_type.__name__}, {attrs_str})"
