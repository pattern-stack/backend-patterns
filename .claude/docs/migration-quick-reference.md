# Pattern Stack Migration Quick Reference

## 🎯 Migration Decision Tree

```
Is it infrastructure/utility code with no business logic?
  └─ YES → **ATOMS** layer
      ├─ Database/ORM related? → `atoms/data/`
      ├─ Security/Auth utility? → `atoms/security/`
      ├─ API utility? → `atoms/api/`
      ├─ Validation utility? → `atoms/validators/`
      ├─ Configuration? → `atoms/config/`
      └─ Shared infrastructure? → `atoms/shared/`

Is it a data model with CRUD operations?
  └─ YES → **FEATURES** layer
      └─ `features/{name}/` (models.py, schemas.py, service.py)

Does it orchestrate business logic?
  └─ YES → **MOLECULES** layer
      ├─ Domain entity with behavior? → `molecules/entities/`
      ├─ Multi-step process? → `molecules/workflows/`
      └─ API with permissions? → `molecules/apis/`

Is it an HTTP endpoint?
  └─ YES → **ORGANISMS** layer
      └─ `organisms/api/v1/{endpoint}.py`
```

## 🚀 10-Step Migration Process

```bash
# 1. Create migration branch
git checkout -b migrate-{component}

# 2. Analyze dependencies
grep -E "^(from|import)" source/file.py

# 3. Create test file FIRST
mkdir -p tests/{layer}/{module}/
vim tests/{layer}/{module}/test_{component}.py

# 4. Run failing tests (TDD)
make test-unit

# 5. Create component directory
mkdir -p app/{layer}/{module}/

# 6. Implement component
vim app/{layer}/{module}/{component}.py

# 7. Run quality checks
make lint && make typecheck

# 8. Validate architecture
python -m tests.utils.AtomicArchitectureValidator app/{layer}/{module}/{component}.py

# 9. Check coverage
make coverage-report

# 10. Commit and PR
git add -A
git commit -m "feat: migrate {component} to {layer}"
git push -u origin migrate-{component}
gh pr create
```

## ✅ Pre-Migration Checklist

- [ ] Component classified (atom/feature/molecule/organism)
- [ ] Dependencies identified
- [ ] Domain-specific code identified for removal
- [ ] Test strategy determined
- [ ] Target location confirmed

## 🔍 Key Questions

1. **What to remove?**
   - Domain-specific names (NBA, fantasy, league)
   - Hardcoded values → make configurable
   - External service calls → abstract behind interfaces

2. **Where does it go?**
   - No business logic → Atoms
   - Data + CRUD → Features
   - Business orchestration → Molecules
   - HTTP endpoints → Organisms

3. **What tests are needed?**
   - Always: Unit tests (>90% coverage)
   - If database: Integration tests
   - If external API: Mock tests

## 📋 Component Templates

### Atom Service
```python
# atoms/{module}/{service}.py
from typing import Protocol

class {Service}Protocol(Protocol):
    """Protocol for {service} operations."""
    pass

class {Service}:
    """Implementation of {service} utilities."""
    pass
```

### Feature Service
```python
# features/{name}/service.py
from sqlalchemy.ext.asyncio import AsyncSession
from .models import {Model}
from .schemas import {Model}Create, {Model}Update

class {Model}Service:
    """Service for {model} CRUD operations."""
    
    async def create(self, db: AsyncSession, data: {Model}Create) -> {Model}:
        pass
```

### Molecule Workflow
```python
# molecules/workflows/{workflow}.py
from typing import Protocol

class {Workflow}:
    """Orchestrates {description}."""
    
    def __init__(self, service1: Service1, service2: Service2):
        self._service1 = service1
        self._service2 = service2
    
    async def execute(self, db: AsyncSession, **kwargs):
        pass
```

### Organism Endpoint
```python
# organisms/api/v1/{endpoint}.py
from fastapi import APIRouter, Depends
from app.organisms.api.deps import get_db

router = APIRouter(prefix="/{endpoint}", tags=["{endpoint}"])

@router.get("/")
async def list_{endpoint}(db: AsyncSession = Depends(get_db)):
    pass
```

## 🚨 Common Issues & Fixes

| Issue | Fix |
|-------|-----|
| Circular import | Move shared code to atoms |
| Cross-feature import | Extract to molecule or atom |
| Domain leakage | Make generic or configurable |
| Low test coverage | Add edge case tests |
| Type errors | Add proper type hints |

## 📊 Quality Gates

Must pass before merge:
- `make lint` ✅
- `make typecheck` ✅
- `make test` (>90% coverage) ✅
- Architecture validation ✅
- PR review ✅

## 🏷️ Commit Message Format

```
feat: migrate {component} to {layer} layer

- Extract from {source}
- Remove domain-specific logic
- Add {X}% test coverage
- Follow atomic architecture
```

## 📌 Quick Commands

```bash
# Full quality check
make quality-check

# Run specific test file
uv run pytest tests/path/to/test.py -v

# Check specific file architecture
python -c "from tests.utils import assert_follows_atomic_architecture; assert_follows_atomic_architecture('app/path/to/file.py')"

# Quick coverage check
uv run pytest --cov=app.{module} tests/{module}/ --cov-report=term
```