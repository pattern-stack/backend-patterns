"""Seed Schema Generator - Introspect Pattern models to generate SeedSpec classes.

Given a Pattern model (SQLAlchemy), this module:
1. Introspects the model's columns and relationships
2. Generates a corresponding SeedSpec dataclass
3. Converts UUID foreign keys to seed_key references
4. Outputs Python code and JSON Schema

This enables automatic generation of seed specifications from existing models,
reducing boilerplate and ensuring seed specs stay in sync with models.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import inspect as sa_inspect

from pattern_stack.atoms.data.database import Base


@dataclass
class FieldInfo:
    """Information about a model field for seed generation.

    Attributes:
        name: Field name
        python_type: Python type (str, int, UUID, etc.)
        is_required: Whether field is required (not nullable, no default)
        is_reference: Whether this is a FK that should be a seed_key reference
        reference_entity: If is_reference, the target entity type name
        default: Default value if any
        description: Field description from docstring/comment
    """

    name: str
    python_type: type
    is_required: bool = False
    is_reference: bool = False
    reference_entity: str | None = None
    default: Any = None
    description: str = ""


@dataclass
class SeedSchemaInfo:
    """Schema information for generating a SeedSpec.

    Attributes:
        model_name: Name of the source model (e.g., "Transaction")
        entity_type: Entity type for the spec (usually same as model_name)
        fields: List of field information
        api_facade: Name of the API facade class to use
        create_method: Name of the create method on the facade
        create_schema: Name of the Pydantic Create schema
    """

    model_name: str
    entity_type: str
    fields: list[FieldInfo] = field(default_factory=list)
    api_facade: str = ""
    create_method: str = "create"
    create_schema: str = ""


def introspect_model(model_class: type[Base]) -> SeedSchemaInfo:
    """Introspect a SQLAlchemy model to extract seed schema information.

    Examines:
    - Column definitions (type, nullable, default)
    - Foreign keys (converted to seed_key references)
    - Pattern configuration (if present)

    Args:
        model_class: SQLAlchemy model class extending Base

    Returns:
        SeedSchemaInfo with extracted field information
    """
    model_name = model_class.__name__
    info = SeedSchemaInfo(
        model_name=model_name,
        entity_type=model_name,
        create_schema=f"{model_name}Create",
    )

    # Get SQLAlchemy mapper
    try:
        mapper = sa_inspect(model_class)
    except Exception:
        # Model not mapped yet
        return info

    # Skip these fields (handled automatically)
    skip_fields = {"id", "created_at", "updated_at", "state", "version"}

    for column in mapper.columns:
        if column.name in skip_fields:
            continue

        field_info = _column_to_field_info(column)
        if field_info:
            info.fields.append(field_info)

    # Sort: required fields first, then alphabetically
    info.fields.sort(key=lambda f: (not f.is_required, f.name))

    return info


def _column_to_field_info(column: Any) -> FieldInfo | None:
    """Convert a SQLAlchemy column to FieldInfo.

    Args:
        column: SQLAlchemy Column object

    Returns:
        FieldInfo or None if column should be skipped
    """
    name = column.name
    python_type = _sqlalchemy_type_to_python(column.type)

    # Check if it's a foreign key
    is_reference = bool(column.foreign_keys)
    reference_entity = None
    if is_reference:
        # Extract the referenced table name
        for fk in column.foreign_keys:
            # fk.column.table.name gives us the table name
            table_name = fk.column.table.name
            # Convert snake_case to PascalCase for entity name
            reference_entity = _table_name_to_class_name(table_name)
            break

        # For references, the seed field should be a string (seed_key)
        # not UUID - the seed_key will be resolved at runtime
        # But we keep python_type as UUID for now, resolve_ref handles it

    # Determine if required
    is_required = not column.nullable and column.default is None

    # Get default value
    default = None
    if column.default is not None:
        if column.default.is_scalar:
            default = column.default.arg
        elif column.default.is_callable:
            # Can't serialize callables, mark as None
            default = None

    return FieldInfo(
        name=name,
        python_type=python_type,
        is_required=is_required,
        is_reference=is_reference,
        reference_entity=reference_entity,
        default=default,
    )


def _sqlalchemy_type_to_python(sa_type: Any) -> type:
    """Map SQLAlchemy type to Python type.

    Args:
        sa_type: SQLAlchemy type instance

    Returns:
        Corresponding Python type
    """
    type_name = type(sa_type).__name__

    mapping = {
        "String": str,
        "Text": str,
        "Integer": int,
        "BigInteger": int,
        "SmallInteger": int,
        "Boolean": bool,
        "Numeric": Decimal,
        "Float": float,
        "Date": date,
        "DateTime": datetime,
        "UUID": UUID,
        "JSON": dict,
        "JSONB": dict,
    }

    return mapping.get(type_name, str)


def _table_name_to_class_name(table_name: str) -> str:
    """Convert snake_case table name to PascalCase class name.

    Args:
        table_name: Database table name (e.g., "financial_accounts")

    Returns:
        Class name (e.g., "FinancialAccount")
    """
    # Handle plural forms
    singular = table_name.rstrip("s") if table_name.endswith("s") else table_name

    # Convert to PascalCase
    parts = singular.split("_")
    return "".join(word.capitalize() for word in parts)


def _python_type_to_str(python_type: type) -> str:
    """Convert Python type to string representation.

    Args:
        python_type: Python type

    Returns:
        String representation for code generation
    """
    if python_type is str:
        return "str"
    if python_type is int:
        return "int"
    if python_type is bool:
        return "bool"
    if python_type is float:
        return "float"
    if python_type is Decimal:
        return "Decimal"
    if python_type is date:
        return "date"
    if python_type is datetime:
        return "datetime"
    if python_type is UUID:
        return "UUID"
    if python_type is dict:
        return "dict[str, Any]"
    return "Any"


def generate_seed_spec_code(info: SeedSchemaInfo) -> str:
    """Generate Python code for a SeedSpec class.

    Args:
        info: Schema information from introspection

    Returns:
        Python source code for the SeedSpec class
    """
    lines = []

    # Imports
    lines.append('"""Generated SeedSpec for {model_name}."""'.format(**vars(info)))
    lines.append("")
    lines.append("from dataclasses import dataclass")
    lines.append("from datetime import date, datetime")
    lines.append("from decimal import Decimal")
    lines.append("from typing import Any, ClassVar")
    lines.append("from uuid import UUID")
    lines.append("")
    lines.append("from pattern_stack.atoms.seeding import SeedSpec, SeedContext")
    lines.append("")
    lines.append("")

    # Class definition
    lines.append("@dataclass")
    lines.append(f"class {info.model_name}Seed(SeedSpec):")
    lines.append(f'    """Seed specification for {info.model_name} entities."""')
    lines.append("")
    lines.append(f'    entity_type: ClassVar[str] = "{info.entity_type}"')
    lines.append("")

    # Fields
    lines.append("    # === Fields ===")
    for f in info.fields:
        type_str = _python_type_to_str(f.python_type)

        # For references, use str | UUID to allow both seed_keys and direct UUIDs
        if f.is_reference:
            type_str = "str | UUID"

        # Build field definition
        if f.is_required:
            lines.append(f"    {f.name}: {type_str}")
        else:
            default_str = repr(f.default) if f.default is not None else "None"
            lines.append(f"    {f.name}: {type_str} | None = {default_str}")

    lines.append("")

    # create method
    lines.append("    async def create(self, ctx: SeedContext) -> UUID:")
    lines.append(f'        """Create {info.model_name} via API facade."""')
    lines.append("        # TODO: Import and use the appropriate API facade")
    lines.append("        # Example:")
    lines.append(f"        # from app.backend.organisms import {info.model_name}")
    lines.append(
        f"        # from app.backend.features.{_to_snake_case(info.model_name)}s.schemas import {info.create_schema}"
    )
    lines.append("        #")
    lines.append(f"        # api = {info.model_name}(ctx.db, ctx.user_id)")
    lines.append(
        f"        # result = await api.create_{_to_snake_case(info.model_name)}("
    )
    lines.append(f"        #     {info.create_schema}(")

    for f in info.fields:
        if f.is_reference:
            lines.append(
                f"        #         {f.name}=self.resolve_ref(ctx, self.{f.name}),"
            )
        else:
            lines.append(f"        #         {f.name}=self.{f.name},")

    lines.append("        #     )")
    lines.append("        # )")
    lines.append('        # return UUID(result["id"])')
    lines.append("        raise NotImplementedError(")
    lines.append(f'            "Implement create() for {info.model_name}Seed. "')
    lines.append('            "See generated template above."')
    lines.append("        )")
    lines.append("")

    return "\n".join(lines)


def generate_json_schema(info: SeedSchemaInfo) -> dict[str, Any]:
    """Generate JSON Schema for a SeedSpec.

    This can be used for:
    - Validating YAML/JSON seed files
    - IDE autocompletion
    - Documentation

    Args:
        info: Schema information from introspection

    Returns:
        JSON Schema dictionary
    """
    properties: dict[str, Any] = {
        "seed_key": {
            "type": "string",
            "description": "Unique identifier for this seed entry",
        }
    }
    required = ["seed_key"]

    for f in info.fields:
        prop: dict[str, Any] = {}

        # Map Python types to JSON Schema types
        if f.python_type in (str,):
            prop["type"] = "string"
        elif f.python_type in (int,):
            prop["type"] = "integer"
        elif f.python_type in (float, Decimal):
            prop["type"] = "number"
        elif f.python_type in (bool,):
            prop["type"] = "boolean"
        elif f.python_type in (date, datetime):
            prop["type"] = "string"
            prop["format"] = "date" if f.python_type is date else "date-time"
        elif f.python_type is UUID:
            prop["type"] = "string"
            prop["format"] = "uuid"
        elif f.python_type is dict:
            prop["type"] = "object"
        else:
            prop["type"] = "string"

        # For references, indicate it's a seed_key or UUID
        if f.is_reference:
            prop["description"] = (
                f"Reference to {f.reference_entity} by seed_key or UUID"
            )

        if f.default is not None:
            prop["default"] = f.default

        properties[f.name] = prop

        if f.is_required:
            required.append(f.name)

    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": f"{info.model_name}Seed",
        "description": f"Seed specification for {info.model_name} entities",
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def _to_snake_case(name: str) -> str:
    """Convert PascalCase to snake_case.

    Args:
        name: PascalCase string

    Returns:
        snake_case string
    """
    import re

    s1 = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub("([a-z0-9])([A-Z])", r"\1_\2", s1).lower()
