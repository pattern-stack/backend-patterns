"""Utility functions for pattern system.

Provides helpers for converting between Pydantic models and SQLAlchemy columns,
and other pattern-related utilities.
"""

import logging
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, get_args, get_origin
from uuid import UUID

from pydantic import BaseModel
from pydantic.fields import FieldInfo
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID


def generate_column_from_pydantic_field(
    field_name: str, field_info: FieldInfo
) -> "Column[Any]":
    """Generate SQLAlchemy column from Pydantic field information.

    Args:
        field_name: Name of the field/column
        field_info: Pydantic FieldInfo object with type and constraints

    Returns:
        SQLAlchemy Column configured based on Pydantic field

    Raises:
        ValueError: If field type cannot be mapped to SQLAlchemy type
    """
    # Get the field type
    field_type = field_info.annotation

    # Handle Optional types
    nullable = not field_info.is_required()
    if get_origin(field_type) is type(Optional):
        args = get_args(field_type)
        if args:
            field_type = args[0]
        nullable = True

    # Map Python/Pydantic types to SQLAlchemy types
    column_type: String | Integer | Numeric[Any] | Boolean | Date | DateTime | PGUUID[Any] | None = None

    if field_type is str:
        # Check for max_length constraint
        max_length = None
        if hasattr(field_info, "metadata"):
            for meta in field_info.metadata:
                if hasattr(meta, "max_length"):
                    max_length = meta.max_length
                    break

        # Also check field_info.max_length directly (Pydantic v2)
        if hasattr(field_info, "max_length") and field_info.max_length:
            max_length = field_info.max_length

        column_type = String(max_length) if max_length else Text()

    elif field_type is int:
        column_type = Integer()

    elif field_type is float:
        column_type = Numeric()

    elif field_type == Decimal:
        # Get precision and scale from constraints if available
        precision = 10
        scale = 2

        if hasattr(field_info, "metadata"):
            for meta in field_info.metadata:
                if hasattr(meta, "decimal_places"):
                    scale = meta.decimal_places
                if hasattr(meta, "max_digits"):
                    precision = meta.max_digits

        # Check for decimal_places and max_digits directly
        if hasattr(field_info, "decimal_places") and field_info.decimal_places:
            scale = field_info.decimal_places
        if hasattr(field_info, "max_digits") and field_info.max_digits:
            precision = field_info.max_digits

        column_type = Numeric(precision, scale)

    elif field_type is bool:
        column_type = Boolean()

    elif field_type is date:
        column_type = Date()

    elif field_type is datetime:
        column_type = DateTime(timezone=True)

    elif field_type is UUID:
        column_type = PGUUID(as_uuid=True)

    elif field_type is list:
        # For lists, we'd typically use a relationship or JSON column
        # For now, we'll skip these
        raise ValueError(f"List fields like {field_name} need manual column definition")

    elif isinstance(field_type, type) and issubclass(field_type, BaseModel):
        # Nested Pydantic models would be relationships
        raise ValueError(
            f"Nested model fields like {field_name} need manual relationship definition"
        )

    else:
        # Try to use the type name as a fallback
        type_name = getattr(field_type, "__name__", str(field_type))
        raise ValueError(
            f"Cannot map type {type_name} to SQLAlchemy column type for field {field_name}"
        )

    # Build the column with constraints
    column_args: list[Any] = []
    column_kwargs: dict[str, Any] = {
        "nullable": nullable,
    }

    # Add default value if specified
    if field_info.default is not None and field_info.default != ...:
        column_kwargs["default"] = field_info.default

    # Add unique constraint if specified
    if hasattr(field_info, "metadata"):
        for meta in field_info.metadata:
            if hasattr(meta, "unique") and meta.unique:
                column_kwargs["unique"] = True
                break

    # Add description as comment
    if field_info.description:
        column_kwargs["comment"] = field_info.description

    return Column(column_type, *column_args, **column_kwargs)


def pydantic_to_sqlalchemy_model(
    pydantic_model: type[BaseModel], table_name: str, base_class: type | None = None
) -> type:
    """Convert a Pydantic model to a SQLAlchemy model class.

    Args:
        pydantic_model: Pydantic model class to convert
        table_name: Name for the database table
        base_class: Base class for the SQLAlchemy model

    Returns:
        SQLAlchemy model class with columns from Pydantic model
    """
    from pattern_stack.atoms.patterns.db_pattern import DBPattern

    if base_class is None:
        base_class = DBPattern

    # Build attributes dict with columns
    attrs = {
        "__tablename__": table_name,
        "Config": pydantic_model,
    }

    # Generate columns for each field
    for field_name, field_info in pydantic_model.model_fields.items():
        try:
            attrs[field_name] = generate_column_from_pydantic_field(
                field_name, field_info
            )
        except ValueError as e:
            # Skip fields that can't be auto-converted
            logging.debug(f"Skipping field {field_name}: {e}")
            continue

    # Create the class
    return type(f"{pydantic_model.__name__}DB", (base_class,), attrs)
