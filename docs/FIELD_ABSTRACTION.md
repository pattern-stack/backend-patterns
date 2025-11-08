# Field Abstraction Guide

The Field abstraction provides a clean, intuitive way to define model attributes in Pattern Stack without needing to understand SQLAlchemy's `Mapped[]` or `mapped_column()` syntax.

## Quick Start

```python
from pattern_stack.atoms.patterns import BasePattern, Field

class Product(BasePattern):
    __tablename__ = "products"

    # Simple required field
    name = Field(str, required=True, max_length=100)

    # Optional field with default
    description = Field(str, nullable=True, max_length=500)

    # Numeric field with validation
    price = Field(float, required=True, min=0.01, max=999999.99)

    # Field with choices
    status = Field(str, default="draft", choices=["draft", "published", "archived"])

    # Boolean with default
    is_featured = Field(bool, default=False)
```

## Progressive Enhancement

Start simple and add constraints as needed:

### Level 1: Basic Fields
```python
# Minimal - just the type
title = Field(str)
count = Field(int)
```

### Level 2: Common Constraints
```python
# Add validation and database constraints
email = Field(str, required=True, unique=True, max_length=320)
age = Field(int, min=0, max=150)
```

### Level 3: Advanced Features
```python
# Complex validation and defaults
priority = Field(
    int,
    required=True,
    min=1,
    max=5,
    default=3,
    description="Task priority (1=low, 5=high)"
)
```

## Field Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `field_type` | type | Python type (str, int, bool, float, UUID, etc.) |
| `required` | bool | Makes field non-nullable (default: False) |
| `nullable` | bool | Explicit nullable setting (overrides required) |
| `unique` | bool | Enforces uniqueness constraint |
| `default` | Any | Default value for the field |
| `min` | float | Minimum value (numeric types) |
| `max` | float | Maximum value (numeric types) |
| `min_length` | int | Minimum string length |
| `max_length` | int | Maximum string length |
| `choices` | list | Valid values for the field |
| `description` | str | Field documentation |

## Benefits Over Raw SQLAlchemy

### Before (SQLAlchemy)
```python
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import String, Integer, CheckConstraint

class Product(BasePattern):
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        comment="Product name"
    )

    stock: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Stock quantity"
    )

    __table_args__ = (
        CheckConstraint("stock >= 0", name="stock_positive"),
    )
```

### After (Field Abstraction)
```python
class Product(BasePattern):
    name = Field(str, required=True, max_length=100, description="Product name")
    stock = Field(int, default=0, min=0, description="Stock quantity")
```

## Type Checking Support (PEP 681)

The Field abstraction uses [PEP 681](https://peps.python.org/pep-0681/) `@dataclass_transform` to provide full type checking support. This means:

- **No type annotations needed**: Just write `name = Field(str, required=True)` 
- **Full IDE support**: Autocomplete, type hints, and go-to-definition work correctly
- **Type safety**: MyPy and other type checkers understand Field types
- **Clean developer experience**: No conflicting annotations or `Field[T]` syntax

### How It Works

1. **BasePattern** is decorated with `@dataclass_transform(field_specifiers=(Field,))`
2. This tells type checkers to treat Field instances like dataclass fields
3. Type stub files (`.pyi`) provide the type information separately
4. At runtime, Fields are transformed to SQLAlchemy Columns via `__init_subclass__`

### Type Stub Files

Each pattern class has a corresponding `.pyi` stub file that provides type information:

- `patterns/fields.pyi` - Field descriptor protocol implementation
- `patterns/base.pyi` - BasePattern with all infrastructure ClassVars
- `patterns/actor.pyi` - ActorPattern typed fields
- `patterns/catalog.pyi` - CatalogPattern typed fields
- `patterns/event.pyi` - EventPattern typed fields

These stub files ensure type checkers understand the actual types of Field attributes after transformation.

## Type Support

Field automatically maps Python types to appropriate SQLAlchemy types:

| Python Type | SQLAlchemy Type |
|------------|-----------------|
| `str` | `String` |
| `int` | `Integer` |
| `bool` | `Boolean` |
| `float` | `Numeric` |
| `Decimal` | `Numeric` |
| `UUID` | `PostgresUUID` |
| `datetime` | `DateTime` |
| `date` | `Date` |

## Validation

Field provides both Python-level and database-level validation:

```python
class Order(BasePattern):
    __tablename__ = "orders"

    # Python validates on assignment
    # Database enforces with CHECK constraint
    quantity = Field(int, required=True, min=1, max=100)

    # String length validation
    customer_name = Field(str, required=True, min_length=2, max_length=100)

    # Choices validation
    status = Field(
        str,
        required=True,
        choices=["pending", "processing", "shipped", "delivered"]
    )
```

## Migration Path

When transitioning existing models to use Field:

```python
# Step 1: Identify mapped_column usage
class OldModel(BasePattern):
    name: Mapped[str] = mapped_column(String(100), nullable=False)

# Step 2: Convert to Field
class NewModel(BasePattern):
    name = Field(str, required=True, max_length=100)
```

## Best Practices

1. **Start Simple**: Use basic Field definitions and add constraints as needed
2. **Use Descriptive Names**: Field names should be self-documenting
3. **Add Descriptions**: Use the `description` parameter for complex fields
4. **Validate Early**: Use min/max constraints to catch errors at the model level
5. **Consistent Defaults**: Use Field defaults instead of __init__ logic

## Examples

### User Model
```python
class User(BasePattern):
    __tablename__ = "users"

    username = Field(str, required=True, unique=True, max_length=50)
    email = Field(str, required=True, unique=True, max_length=320)
    age = Field(int, nullable=True, min=13, max=150)
    is_active = Field(bool, default=True)
    created_at = Field(datetime, default=datetime.utcnow)
```

### Product Catalog
```python
class Product(BasePattern):
    __tablename__ = "products"

    sku = Field(str, required=True, unique=True, max_length=50)
    name = Field(str, required=True, max_length=200)
    price = Field(Decimal, required=True, min=0)
    stock_quantity = Field(int, default=0, min=0)
    category = Field(str, required=True, choices=["electronics", "clothing", "food"])
```

## Future Enhancements (Planned)

- **Index Support**: `Field(str, index=True)`
- **Composite Constraints**: Multi-field uniqueness
- **Custom Validators**: `Field(str, validator=email_validator)`
- **Computed Fields**: `Field(str, computed=lambda obj: f"{obj.first} {obj.last}")`
- **Field Helpers**: Pre-configured field types like `EmailField()`, `MoneyField()`
