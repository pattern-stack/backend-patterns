# Pattern Stack MyPy Plugin

The Pattern Stack mypy plugin provides intelligent type inference for the Field abstraction, enabling full type safety without complex SQLAlchemy type annotations.

## Table of Contents

- [Overview](#overview)
- [Installation](#installation)
- [What the Plugin Provides](#what-the-plugin-provides)
- [Usage Examples](#usage-examples)
- [Type Inference Details](#type-inference-details)
- [Validation and Error Messages](#validation-and-error-messages)
- [Common Patterns](#common-patterns)
- [Known Limitations](#known-limitations)
- [Troubleshooting](#troubleshooting)

## Overview

The mypy plugin transforms Pattern Stack's Field abstraction into properly typed attributes:

```python
from pattern_stack.atoms.patterns import BasePattern, Field

class Product(BasePattern):
    __tablename__ = "products"

    # You write this simple Field definition
    name = Field(str, required=True)
    price = Field(Decimal, required=True)
    stock = Field(int, default=0)
```

**Without the plugin**, mypy would see `name` as type `Field[str]`, requiring complex type annotations.

**With the plugin**, mypy correctly infers:
- Instance access: `product.name` → `str`
- Class access: `Product.name` → `InstrumentedAttribute[str]` (for SQLAlchemy queries)
- Constructor: `Product(name="Widget", price=Decimal("9.99"))` with full type checking

## Installation

### 1. Add Plugin to pyproject.toml

The plugin should already be configured in your `pyproject.toml`:

```toml
[tool.mypy]
plugins = ["pattern_stack.mypy_plugin"]
```

If you're setting up a new project, ensure the plugin is listed alongside other mypy plugins:

```toml
[tool.mypy]
plugins = [
    "pydantic.mypy",
    "sqlalchemy.ext.mypy.plugin",
    "pattern_stack.mypy_plugin"  # Pattern Stack plugin
]
```

### 2. Verify Installation

Run mypy on a file with Pattern classes to verify the plugin loads:

```bash
uv run mypy pattern_stack/atoms/patterns/base.py
```

You should see no errors about Field types.

### 3. IDE Integration

Most IDEs that support mypy will automatically use the plugin:

- **PyCharm**: Enable mypy in Settings → Tools → Python Integrated Tools
- **VS Code**: Install the Pylance extension (uses pyright, which doesn't support mypy plugins)
- **Vim/Neovim**: Use ALE or coc-pyright with mypy integration

## What the Plugin Provides

### 1. Field Type Transformation

Transforms `Field[T]` class attributes to `T` instance attributes:

```python
class Product(BasePattern):
    name = Field(str, required=True)
    price = Field(Decimal, required=True)

# Mypy sees:
product = Product(name="Widget", price=Decimal("9.99"))
reveal_type(product.name)   # Revealed type is "str"
reveal_type(product.price)  # Revealed type is "Decimal"
```

### 2. Automatic __init__ Signature Generation

Generates accurate constructor signatures based on Field definitions:

```python
class Product(BasePattern):
    name = Field(str, required=True)
    price = Field(Decimal, required=True)
    stock = Field(int, default=0)
    category_id = Field(UUID, nullable=True)

# Mypy understands this constructor:
Product(
    name="Widget",           # Required: str
    price=Decimal("9.99"),   # Required: Decimal
    stock=5,                 # Optional: int (has default)
    category_id=None         # Optional: UUID | None
)

# Mypy catches errors:
Product()  # Error: Missing required arguments "name" and "price"
Product(name="Widget")  # Error: Missing required argument "price"
Product(name=123)  # Error: Argument "name" has incompatible type "int"; expected "str"
```

### 3. Class-Level Access for Queries

Returns `InstrumentedAttribute[T]` for SQLAlchemy query building:

```python
from sqlalchemy import select

# Class-level access for queries
stmt = select(Product).where(Product.name == "Widget")
# Product.name has type InstrumentedAttribute[str]

# This enables proper query type checking
stmt = stmt.where(Product.price > Decimal("10.00"))  # OK
stmt = stmt.where(Product.price > "invalid")  # Error: type mismatch
```

### 4. Inheritance Support

Works with both direct and indirect inheritance:

```python
# Direct inheritance
class Product(BasePattern):
    name = Field(str, required=True)

# Indirect inheritance (ExtendedProduct inherits from Product)
class ExtendedProduct(Product):
    description = Field(str, nullable=True)

# Both get full type inference
product = Product(name="Widget")
extended = ExtendedProduct(name="Advanced Widget", description="Long text...")
```

### 5. Helpful Validation Errors

Detects common Field definition mistakes:

```python
class Product(BasePattern):
    # Error: Field uses string "str" as type
    name = Field("str")  # Should be: Field(str)

    # Error: Conflicting options
    status = Field(str, required=True, nullable=True)

    # Error: Type mismatch in choices
    priority = Field(int, choices=["low", "high"])  # Should be [1, 2, 3]
```

## Usage Examples

### Basic Field Types

```python
from decimal import Decimal
from datetime import datetime
from uuid import UUID
from pattern_stack.atoms.patterns import BasePattern, Field

class Product(BasePattern):
    __tablename__ = "products"

    # Simple types
    name = Field(str, required=True)
    description = Field(str, nullable=True)

    # Numeric types
    price = Field(Decimal, required=True)
    stock = Field(int, default=0)
    weight = Field(float, nullable=True)

    # Boolean
    is_active = Field(bool, default=True)

    # UUID (common for IDs)
    category_id = Field(UUID, foreign_key="categories.id")

    # Datetime
    created_at = Field(datetime, server_default="NOW()")
```

### Required vs Optional Fields

```python
class Invoice(BasePattern):
    __tablename__ = "invoices"

    # Required: must be provided in constructor
    invoice_number = Field(str, required=True, unique=True)
    customer_name = Field(str, required=True)

    # Optional with default: can be omitted
    status = Field(str, default="draft")
    is_paid = Field(bool, default=False)

    # Optional nullable: can be None
    notes = Field(str, nullable=True)
    paid_date = Field(datetime, nullable=True)

# Type-safe constructor calls:
invoice = Invoice(
    invoice_number="INV-001",
    customer_name="Acme Corp"
    # status, is_paid default to their values
    # notes, paid_date can be None
)

# Mypy catches missing required fields:
Invoice()  # Error: Missing required arguments
```

### Foreign Keys and Relationships

```python
class Category(BasePattern):
    __tablename__ = "categories"

    name = Field(str, required=True, unique=True)

class Product(BasePattern):
    __tablename__ = "products"

    name = Field(str, required=True)

    # Foreign key with proper type checking
    category_id = Field(UUID, foreign_key="categories.id", required=True, index=True)

# Type-safe foreign key usage:
from uuid import uuid4

category_id = uuid4()
product = Product(name="Widget", category_id=category_id)

# Mypy catches type errors:
product = Product(name="Widget", category_id="invalid")  # Error: wrong type
```

### Choices and Enums

```python
class Task(BasePattern):
    __tablename__ = "tasks"

    title = Field(str, required=True)

    # Choices as list
    status = Field(str, required=True, choices=["todo", "in_progress", "done"])
    priority = Field(int, default=1, choices=[1, 2, 3, 4, 5])

# Mypy validates the type of choices matches the field type
# (Wrong) priority = Field(int, choices=["low", "high"])  # Plugin error!
```

### Using Patterns in Functions

```python
def calculate_total(product: Product, quantity: int) -> Decimal:
    """Calculate order total.

    Mypy knows product.price is Decimal, so return type is correct.
    """
    return product.price * quantity

def format_product_name(product: Product) -> str:
    """Format product display name.

    Mypy knows product.name is str.
    """
    return product.name.upper()

# Mypy catches type errors:
def bad_function(product: Product) -> None:
    # Error: Cannot call upper() on Decimal
    price_upper = product.price.upper()
```

## Type Inference Details

### Instance Access

When accessing fields on an instance, mypy infers the underlying type:

```python
product = Product(name="Widget", price=Decimal("9.99"))

# Instance access returns the actual type
name: str = product.name           # OK
price: Decimal = product.price     # OK
wrong: int = product.name          # Error: incompatible types
```

### Class Access (SQLAlchemy Queries)

When accessing fields on the class, mypy returns `InstrumentedAttribute[T]`:

```python
from sqlalchemy import select

# Class access for building queries
stmt = select(Product).where(Product.name == "Widget")

# Product.name has type: InstrumentedAttribute[str]
# This enables SQLAlchemy's query building with type safety
```

### Optional vs Nullable Fields

The plugin understands nullability:

```python
class Example(BasePattern):
    required_field = Field(str, required=True)      # str
    optional_default = Field(str, default="test")   # str
    optional_nullable = Field(str, nullable=True)   # str | None

# Type inference:
example = Example(required_field="test")
reveal_type(example.required_field)     # str
reveal_type(example.optional_default)   # str
reveal_type(example.optional_nullable)  # str | None

# Mypy catches None assignment errors:
example.required_field = None   # Error: incompatible type
example.optional_nullable = None  # OK
```

## Validation and Error Messages

The plugin validates Field definitions and provides helpful error messages:

### Error: String Type Instead of Type Object

```python
class Product(BasePattern):
    name = Field("str", required=True)  # Wrong!

# Error message:
# Field "name" uses string "str" as type. Use the actual type: Field(str, ...).
# Pattern Stack Fields expect a type object, not a string
```

**Fix**: Use the type object directly:
```python
name = Field(str, required=True)  # Correct
```

### Error: Conflicting Options

```python
class Product(BasePattern):
    status = Field(str, required=True, nullable=True)  # Contradictory!

# Error message:
# Field "status" has conflicting options: required=True and nullable=True.
# A required field cannot be nullable. Use either required=True or nullable=True, not both
```

**Fix**: Choose one:
```python
status = Field(str, required=True)   # Must be provided
# OR
status = Field(str, nullable=True)   # Can be None
```

### Error: Type Mismatch in Choices

```python
class Task(BasePattern):
    priority = Field(int, choices=["low", "medium", "high"])  # Wrong type!

# Error message:
# Field "priority" has type mismatch: choices contain str but field type is int.
# Choices must match the field type
```

**Fix**: Use matching types:
```python
priority = Field(int, choices=[1, 2, 3])  # Correct
# OR
priority = Field(str, choices=["low", "medium", "high"])  # Also correct
```

## Common Patterns

### User-Defined Patterns

The plugin works for any class inheriting from Pattern base classes:

```python
# Your application code
from pattern_stack.atoms.patterns import BasePattern, Field

class CustomModel(BasePattern):
    """Your custom business model."""
    __tablename__ = "custom_models"

    business_field = Field(str, required=True)
    domain_field = Field(int, default=0)

# Full type inference works immediately:
model = CustomModel(business_field="test")
reveal_type(model.business_field)  # str
```

### Multi-Level Inheritance

```python
# Base pattern
class BaseProduct(BasePattern):
    __tablename__ = "products"

    name = Field(str, required=True)
    price = Field(Decimal, required=True)

# Extended pattern
class DigitalProduct(BaseProduct):
    __tablename__ = "digital_products"

    download_url = Field(str, required=True)
    file_size = Field(int, required=True)

# Both levels get full type inference:
digital = DigitalProduct(
    name="Ebook",
    price=Decimal("9.99"),
    download_url="https://example.com/download",
    file_size=1024000
)
```

### Mixing Pattern and Non-Pattern Classes

```python
class Helper:
    """Regular Python class - plugin ignores this."""
    value: str

class Product(BasePattern):
    """Pattern class - plugin processes this."""
    __tablename__ = "products"

    name = Field(str, required=True)
```

## Known Limitations

### 1. Stub Files (.pyi) Not Required

The plugin provides full type inference without stub files. You **do not** need to create `.pyi` files for your Pattern classes.

### 2. reveal_type() in Production Code

The `reveal_type()` function is a mypy debugging utility and will cause runtime errors. Only use it for debugging type inference:

```python
# OK for debugging:
if TYPE_CHECKING:
    reveal_type(product.name)

# NOT OK in production:
reveal_type(product.name)  # RuntimeError: reveal_type is not defined
```

### 3. Dynamic Field Creation

The plugin analyzes static Field definitions. Dynamic field creation won't be type-checked:

```python
# This won't get proper type inference:
for field_name in ["name", "price"]:
    setattr(Product, field_name, Field(str))
```

### 4. Plugin Load Order

If you're using multiple mypy plugins, load order matters. Pattern Stack's plugin should be listed after SQLAlchemy's:

```toml
[tool.mypy]
plugins = [
    "sqlalchemy.ext.mypy.plugin",
    "pattern_stack.mypy_plugin"  # After SQLAlchemy
]
```

### 5. IDE Support

The plugin works with mypy directly. IDEs using Pylance/Pyright (like VS Code's default Python extension) won't use mypy plugins. For full IDE integration, configure your IDE to use mypy for type checking.

## Troubleshooting

### Plugin Not Loading

**Symptom**: Mypy reports Field types as `Field[T]` instead of `T`

**Solutions**:
1. Verify plugin is in `pyproject.toml`:
   ```toml
   [tool.mypy]
   plugins = ["pattern_stack.mypy_plugin"]
   ```

2. Check mypy can import the plugin:
   ```bash
   uv run python -c "from pattern_stack.mypy_plugin import plugin; print('OK')"
   ```

3. Run mypy with verbose flag to see plugin loading:
   ```bash
   uv run mypy --verbose pattern_stack/
   ```

### Type Errors on Valid Code

**Symptom**: Mypy reports type errors on code that should be valid

**Solutions**:
1. Ensure you're using the correct Field import:
   ```python
   from pattern_stack.atoms.patterns.fields import Field
   # OR
   from pattern_stack.atoms.patterns import Field
   ```

2. Check that your class inherits from a Pattern base:
   ```python
   from pattern_stack.atoms.patterns import BasePattern

   class MyModel(BasePattern):  # Must inherit from BasePattern
       ...
   ```

3. Verify Field definitions are at class level, not instance level:
   ```python
   # Correct:
   class Product(BasePattern):
       name = Field(str)

   # Wrong:
   class Product(BasePattern):
       def __init__(self):
           self.name = Field(str)  # Won't be processed
   ```

### Constructor Type Errors

**Symptom**: Mypy reports errors on valid constructor calls

**Solutions**:
1. Check for typos in field names:
   ```python
   Product(nmae="Widget")  # Error: unexpected keyword argument "nmae"
   ```

2. Ensure required fields are provided:
   ```python
   class Product(BasePattern):
       name = Field(str, required=True)

   Product()  # Error: missing required argument "name"
   Product(name="Widget")  # OK
   ```

3. Check field types match:
   ```python
   Product(name=123)  # Error: incompatible type "int"; expected "str"
   ```

### Performance Issues

**Symptom**: Mypy runs slowly on large projects

**Solutions**:
1. Use mypy's incremental mode (default):
   ```bash
   uv run mypy pattern_stack/  # Uses cache automatically
   ```

2. Exclude test directories if not needed:
   ```toml
   [tool.mypy]
   exclude = ["pattern_stack/__tests__"]
   ```

3. Use parallel checking:
   ```bash
   uv run mypy -j auto pattern_stack/
   ```

### Getting Help

If you encounter issues not covered here:

1. Check the Pattern Stack documentation: `docs/FIELD_ABSTRACTION.md`
2. Review test examples: `pattern_stack/__tests__/mypy_plugin/`
3. Run architecture validation: `make validate`
4. File an issue with:
   - Mypy version: `uv run mypy --version`
   - Python version: `python --version`
   - Minimal reproduction code
   - Full mypy output with `--show-traceback`

## Related Documentation

- [Field Abstraction Guide](FIELD_ABSTRACTION.md) - Complete Field API reference
- [Field Migration Guide](FIELD_MIGRATION_GUIDE.md) - Migrating from SQLAlchemy
- [Architecture Validation](../pattern_stack/core/validator.py) - Atomic architecture rules
