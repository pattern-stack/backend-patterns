# Field Migration Guide

## Overview
Pattern Stack has migrated from raw SQLAlchemy `Mapped[]` + `mapped_column()` to the cleaner `Field()` abstraction.

## Why Field?
- Cleaner, more intuitive syntax
- Progressive enhancement (simple to complex)
- No SQLAlchemy knowledge required
- Type-safe and validated
- Consistent with modern Python frameworks

## Before & After Examples

### Simple Field
**Before:**
```python
name: Mapped[str] = mapped_column(String(100), nullable=False)
```

**After:**
```python
name = Field(str, required=True, max_length=100)
```

### Indexed Field
**Before:**
```python
email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
```

**After:**
```python
email = Field(str, required=True, unique=True, index=True, max_length=320)
```

### Foreign Key
**Before:**
```python
user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
```

**After:**
```python
user_id = Field(UUID, foreign_key="users.id", required=True, index=True)
```

### Numeric with Defaults
**Before:**
```python
balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
```

**After:**
```python
balance = Field(Decimal, default=Decimal("0.00"), required=True)
```

### Timestamp Fields
**Before:**
```python
created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    nullable=False,
    server_default=text("CURRENT_TIMESTAMP")
)
```

**After:**
```python
created_at = Field(datetime, required=True, server_default=text("CURRENT_TIMESTAMP"))
```

### Optional Fields (Nullable)
**Before:**
```python
middle_name: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
```

**After:**
```python
middle_name = Field(str, nullable=True, max_length=50)
```

### Boolean with Server Default
**Before:**
```python
is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
```

**After:**
```python
is_active = Field(bool, required=True, server_default=text("TRUE"))
```

### Integer with Constraints
**Before:**
```python
age: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
```

**After:**
```python
age = Field(int, required=True, index=True, min=0, max=150)
```

## Field Parameters

| Parameter | Description | Example |
|-----------|-------------|---------|
| `field_type` | Python type | `str`, `int`, `UUID`, `Decimal` |
| `required` | Non-nullable | `required=True` |
| `nullable` | Explicitly nullable | `nullable=True` |
| `unique` | Unique constraint | `unique=True` |
| `index` | Create index | `index=True` |
| `default` | Python default | `default=0` |
| `server_default` | SQL default | `server_default=text("NOW()")` |
| `onupdate` | Update trigger | `onupdate=lambda: datetime.now()` |
| `foreign_key` | FK constraint | `foreign_key="users.id"` |
| `max_length` | String max | `max_length=255` |
| `min_length` | String min | `min_length=3` |
| `min` | Numeric min | `min=0` |
| `max` | Numeric max | `max=100` |
| `choices` | Valid values | `choices=["draft", "published"]` |
| `description` | Documentation | `description="User email address"` |

## Migration Checklist

- [ ] Replace `Mapped[T]` with direct type annotation or none
- [ ] Replace `mapped_column(...)` with `Field(...)`
- [ ] Remove unused SQLAlchemy imports (`Mapped`, `mapped_column`)
- [ ] Keep imports for types used by Field (`text`, `ForeignKey` if not using foreign_key param)
- [ ] Preserve all constraints and behaviors
- [ ] Run tests to verify
- [ ] Update any custom validation logic if needed

## Common Patterns

### ActorPattern Fields
```python
display_name = Field(str, required=True, max_length=255, index=True)
actor_type = Field(str, required=True, max_length=50, index=True)
email = Field(str, nullable=True, max_length=320, index=True)
```

### CatalogPattern Fields
```python
sku = Field(str, required=True, unique=True, max_length=100, index=True)
stock_quantity = Field(int, default=0, required=True, index=True)
base_price = Field(Decimal, nullable=True)
```

### EventPattern State Field
```python
state = Field(str, required=True, max_length=50, index=True)
```

### TemporalPattern Fields
```python
valid_from = Field(datetime, required=True, index=True)
valid_to = Field(datetime, nullable=True, index=True)
is_current = Field(bool, default=True, index=True)
```

### HierarchicalPattern Fields
```python
parent_id = Field(UUID, foreign_key="categories.id", nullable=True, index=True)
path = Field(str, required=True, unique=True, max_length=1000)
depth = Field(int, default=0, required=True, index=True)
```

## Real-World Migration Example

### Before: Traditional SQLAlchemy Model
```python
from typing import Optional
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from sqlalchemy import String, Integer, Numeric, DateTime, Boolean, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column
from pattern_stack.atoms.patterns import BasePattern, CatalogPattern

class Product(CatalogPattern):
    __tablename__ = "products"

    # Fields using old approach
    sku: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    category_id: Mapped[UUID] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("FALSE"))
    last_restocked: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
```

### After: Clean Field Abstraction
```python
from uuid import UUID
from datetime import datetime
from decimal import Decimal
from pattern_stack.atoms.patterns import BasePattern, CatalogPattern, Field

class Product(CatalogPattern):
    __tablename__ = "products"

    # Clean, intuitive field definitions
    sku = Field(str, required=True, unique=True, max_length=100, index=True)
    price = Field(Decimal, required=True, min=0.01)
    stock_quantity = Field(int, default=0, required=True, index=True, min=0)
    category_id = Field(UUID, foreign_key="categories.id", required=True, index=True)
    is_featured = Field(bool, required=True, server_default=text("FALSE"))
    last_restocked = Field(datetime, nullable=True)
```

## Troubleshooting

**Q: My field needs both default and server_default?**
A: Rare but valid - Field supports both. Use `default` for Python instances, `server_default` for DB inserts.

**Q: How do I handle relationships?**
A: Use `foreign_key` parameter for simple FKs. For complex relationships with backref/lazy loading, continue using SQLAlchemy relationship().

**Q: What about JSON fields?**
A: Use `Field(dict)` or `Field(list)` - SQLAlchemy will infer JSON type.

**Q: Can I mix Field and mapped_column?**
A: Yes, but not recommended. Consistency is better.

**Q: Do I need type annotations on Field definitions?**
A: No! Field handles type information internally. Simply write `name = Field(str)` instead of `name: Mapped[str] = ...`

**Q: What if I need custom SQLAlchemy column arguments?**
A: Field supports a `**kwargs` parameter that passes through to SQLAlchemy's Column/mapped_column for advanced cases.

**Q: How do I migrate composite indexes?**
A: Composite indexes are defined at the model level using `__table_args__`, not in Field definitions. This remains unchanged.

## Migration Strategy

### 1. Start with New Models
Begin using Field for all new models to get familiar with the syntax.

### 2. Migrate Pattern Mixins
Update pattern mixins (CatalogPattern, ActorPattern, etc.) to use Field - this benefits all models using those patterns.

### 3. Migrate High-Traffic Models
Update frequently-used models to Field for maximum benefit.

### 4. Batch Update Remaining Models
Migrate remaining models in logical groups (by feature or domain).

### 5. Clean Up Imports
Remove unused SQLAlchemy imports once migration is complete.

## Testing After Migration

```bash
# Run full test suite
make test

# Run architecture validation
make validate

# Check for any type errors
make typecheck

# Verify database schema matches expectations
make db-reset && make migrate
```

## See Also
- [FIELD_ABSTRACTION.md](FIELD_ABSTRACTION.md) - Complete Field guide
- [LINEAR_FIELD_PROJECT.md](LINEAR_FIELD_PROJECT.md) - Field enhancement project plan
- [Pattern Stack Architecture](../README.md#architecture)
- [CLAUDE.md](../CLAUDE.md) - Project development guide
