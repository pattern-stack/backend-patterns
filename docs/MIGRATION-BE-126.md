# Migration Guide: BE-126 Restructure

## Breaking Changes

### Framework Scope Changed

Pattern Stack framework now contains **only the `atoms/` layer**. The framework provides building blocks - you build your own features, molecules, and organisms in YOUR application code.

### What Was Removed

The following directories were deleted from the framework:
- `pattern_stack/features/` (auth, users examples)
- `pattern_stack/molecules/` (entities, apis examples)
- `pattern_stack/organisms/` (api, cli examples)
- `pattern_stack/main.py` (replaced by `pattern_stack/atoms/app/`)

These were **example code**, not framework code. They are now only in `examples/finance_tracker/` as reference implementations.

### Import Changes

#### Application Factory

**Old (deprecated):**
```python
from pattern_stack.main import create_app, app

# Using the default app instance
app = create_app()
```

**New:**
```python
from pattern_stack.atoms.app import create_app

# Create your own app instance
app = create_app()
```

#### Example Code Imports

**Old (will fail):**
```python
from pattern_stack.features.users import UserService, User
from pattern_stack.molecules.entities import UserEntity
from pattern_stack.organisms.api.dependencies import get_database
```

**New (build in YOUR app):**
```python
from my_app.features.users import UserService, User
from my_app.molecules.entities import UserEntity
from my_app.organisms.api.dependencies import get_database
```

## Migration Steps

### 1. Update Import Statements

Replace all imports from `pattern_stack.features`, `pattern_stack.molecules`, and `pattern_stack.organisms` with imports from your own application modules.

**Find and replace:**
```bash
# Find all imports from deleted modules
grep -r "from pattern_stack.features" .
grep -r "from pattern_stack.molecules" .
grep -r "from pattern_stack.organisms" .
grep -r "from pattern_stack.main import" .
```

### 2. Copy Example Code (If Needed)

If you were using the framework's example features/molecules/organisms, copy them to your application:

```bash
# Copy from finance_tracker example as reference
cp -r examples/finance_tracker/features/users my_app/features/
cp -r examples/finance_tracker/molecules/entities my_app/molecules/
cp -r examples/finance_tracker/organisms/api my_app/organisms/
```

Then update imports in the copied files to use `my_app` instead of `pattern_stack`.

### 3. Update Application Factory Usage

If you were using `pattern_stack.main.app`:

**Before:**
```python
# main.py or app.py
from pattern_stack.main import app

# That's it - used the framework's default app
```

**After:**
```python
# my_app/main.py
from pattern_stack.atoms.app import create_app
from my_app.config import get_settings

# Create your own app
app = create_app(get_settings())

# Add your routes
from my_app.organisms.api import routers
app.include_router(routers.users)
app.include_router(routers.products)
```

### 4. Update ASGI Server Command

If you were running the framework directly:

**Before:**
```bash
uvicorn pattern_stack.main:app --reload
```

**After:**
```bash
uvicorn my_app.main:app --reload
```

## What You Get From The Framework

Pattern Stack still provides all the **atoms/** building blocks:

### Application Factory (`atoms/app/`)
```python
from pattern_stack.atoms.app import create_app

app = create_app()  # Pre-configured with CORS, logging, health endpoints
```

### Pattern Base Classes (`atoms/patterns/`)
```python
from pattern_stack.atoms.patterns import (
    BasePattern,
    CatalogPattern,
    ActorPattern,
    EventPattern,
    Field
)

class Product(CatalogPattern):
    __tablename__ = "products"

    warranty_months = Field(int, default=12)
```

### Database Layer (`atoms/data/`)
```python
from pattern_stack.atoms.data import get_database_manager, DatabaseSession
```

### Security (`atoms/security/`)
```python
from pattern_stack.atoms.security import hash_password, verify_password, create_jwt_token
```

### API Utilities (`atoms/api/`)
```python
from pattern_stack.atoms.api.exceptions import NotFoundException, BadRequestException
from pattern_stack.atoms.api.pagination import PaginationParams
```

### Cache Subsystem (`atoms/cache/`)
```python
from pattern_stack.atoms.cache import get_cache

cache = get_cache()
await cache.set("key", "value", ttl=60)
```

### Configuration (`atoms/config/`)
```python
from pattern_stack.atoms.config.settings import Settings, get_settings

settings = get_settings()
```

## Reference Implementation

See `examples/finance_tracker/` for a complete working application that demonstrates:
- How to structure features, molecules, and organisms
- How to use the atoms layer building blocks
- How to create a FastAPI application with Pattern Stack
- Proper import patterns and layer separation

## Questions?

If you encounter issues during migration:

1. Check `examples/finance_tracker/` for working patterns
2. Review updated `README.md` and `CLAUDE.md` for architecture guidance
3. File an issue at https://github.com/pattern-stack/backend-patterns/issues

## Summary

**Key takeaway:** Pattern Stack is now a **framework of building blocks**, not a complete application scaffold. You build your features/molecules/organisms using the framework's atoms layer.

This gives you:
- ✅ Clear framework boundary (atoms only)
- ✅ Freedom to structure your app however you want
- ✅ Reusable patterns without unnecessary coupling
- ✅ Better separation between framework and application code
