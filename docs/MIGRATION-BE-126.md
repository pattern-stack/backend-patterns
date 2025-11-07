# Migration Guide: BE-126 - Pattern Stack Restructure

## Overview

BE-126 restructures Pattern Stack to clarify the framework boundary. **Pattern Stack is now atoms-only** - the framework provides building blocks, and users create their own features, molecules, and organisms in their applications.

## Breaking Changes

### Framework Scope Changed

**Before BE-126:**
- `pattern_stack/features/` - Example auth/users features
- `pattern_stack/molecules/` - Example entities/apis
- `pattern_stack/organisms/` - Example API routes/CLI
- `pattern_stack/main.py` - App factory

**After BE-126:**
- `pattern_stack/atoms/` - Framework building blocks only
- `pattern_stack/atoms/app/` - App factory (moved from main.py)
- All example code removed from framework

### Key Changes

1. **App factory moved** from `pattern_stack.main` to `pattern_stack.atoms.app`
2. **Non-framework code removed**: features/, molecules/, organisms/ deleted
3. **Framework scope clarified**: Only atoms/ is the framework
4. **User applications** must define their own features/molecules/organisms

## Migration Steps

### Step 1: Update App Creation

**Old way (no longer works):**
```python
from pattern_stack.main import create_app

app = create_app()
```

**New way:**
```python
from pattern_stack.atoms.app import create_app

app = create_app()  # Same API, different location
```

The `create_app()` function signature is unchanged - just the import path changed.

### Step 2: Copy Framework Example Code

If you were using `pattern_stack.features.users.UserService` or similar:

1. **Copy** the deleted code from a previous version:
   - `pattern_stack/features/` → `your_app/features/`
   - `pattern_stack/molecules/` → `your_app/molecules/`
   - `pattern_stack/organisms/` → `your_app/organisms/`

2. **Update imports** in copied code:
   ```python
   # OLD: from pattern_stack.atoms...
   # Already correct - atoms imports don't change

   # NEW: Cross-layer imports in YOUR app
   from your_app.features.users import UserService
   from your_app.molecules.entities import UserEntity
   ```

### Step 3: Reference Implementation

See `examples/finance_tracker/` for the correct pattern:

- **Atoms**: Framework building blocks from `pattern_stack.atoms`
- **Features**: User's data services in `examples/finance_tracker/features/`
- **Molecules**: User's entities in `examples/finance_tracker/molecules/`
- **Organisms**: User's API/CLI in `examples/finance_tracker/organisms/`

### Step 4: Validate Your Structure

Run architecture validation to ensure proper layer separation:

```bash
# Validate your app's architecture
make validate

# Should show:
# - features can only import from atoms
# - molecules can import from features and atoms
# - organisms can import from all layers
```

## What Stayed the Same

### Framework Building Blocks
All atoms remain unchanged:
- `pattern_stack.atoms.patterns` - All patterns (Base, Catalog, Actor, Event, etc.)
- `pattern_stack.atoms.security` - Auth, JWT, hashing
- `pattern_stack.atoms.data` - Database utilities
- `pattern_stack.atoms.cache` - Caching subsystem
- `pattern_stack.atoms.api` - API utilities
- `pattern_stack.atoms.validators` - Validators
- `pattern_stack.atoms.config` - Configuration
- `pattern_stack.atoms.shared` - Shared utilities

### No Changes to:
- Model definitions (BasePattern, patterns)
- Service development patterns
- Testing utilities
- Type checking (mypy)
- Database configuration
- Caching backend selection

## FAQ

### Can I still use pattern_stack.features?

No. The framework no longer ships with example features. You must create your own:

```python
# Create in YOUR app
from your_app.features.users import UserService
from pattern_stack.atoms.patterns import ActorPattern
```

### Do I need to use create_app()?

No. It's optional convenience. You can create your own FastAPI app:

```python
from fastapi import FastAPI

app = FastAPI(
    title="My App",
    version="1.0.0",
)

# Add your routes
from my_app.organisms.api import routers
app.include_router(routers.users)
```

But `create_app()` provides pre-configured middleware, exception handlers, and health endpoints.

### What if I was extending framework patterns?

Continue extending `pattern_stack.atoms.patterns.*`:

```python
from pattern_stack.atoms.patterns import CatalogPattern, Field

class Product(CatalogPattern):
    # Your custom fields
    manufacturer = Field(str, required=True)
```

### Where do I find the deleted example code?

Check commit history or the previous version tag. To use old code:

```bash
# Find the last version with example code
git log --oneline | grep -i "features\|molecules"

# Checkout specific files
git show COMMIT_SHA:pattern_stack/features/users/ > my_app/features/users/
```

## Support

For questions about the new structure:
1. See `CLAUDE.md` - Architecture documentation
2. Review `examples/finance_tracker/` - Reference implementation
3. Check `README.md` - Updated architecture overview

## Timeline

- **BE-126 merged**: Framework becomes atoms-only
- **Breaking change**: Imports from pattern_stack.features/molecules/organisms no longer work
- **No deprecation period**: Full immediate change
- **Migration required**: All projects must update imports

## Related Issues

- BE-126: Restructure Pattern Stack - Remove non-framework code
- See .claude/config/project-config.md for architecture details
