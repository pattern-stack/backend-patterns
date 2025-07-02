---
tags: [guides, architecture]
aliases: ["Architecture Guide", "Backend Guide"]
created: 2024-01-02
---

# Backend Architecture Guide

## Overview

This guide covers the Atomic Architecture pattern with a pragmatic hybrid approach for Python backend development.

## Architecture Layers

### 1. Atoms (Foundation Layer)
- **Purpose**: Shared utilities and infrastructure
- **Contents**: Database config, auth, validators, external API clients, global events
- **Location**: `atoms/`

### 2. Features (Domain Layer)
- **Purpose**: Core business logic for single domains
- **Contents**: Models, schemas, services with business rules
- **Location**: `features/`
- **Rule**: Features cannot import from each other

### 3. Molecules (Orchestration Layer)
- **Purpose**: Coordinate features and enforce permissions
- **Contents**: API facades (with permissions), workflows (multi-feature)
- **Location**: `molecules/`
- **Rule**: All permission checks happen here

### 4. Organisms (Interface Layer)
- **Purpose**: Thin interface adapters
- **Contents**: HTTP endpoints, CLI commands, WebSocket handlers
- **Location**: `organisms/`
- **Rule**: Minimal logic, just parameter handling

## Development Workflow

### Creating a New Feature

1. Use the [Feature Module Template V2](../patterns/FEATURE_MODULE_TEMPLATE_V2.md)
2. Create feature directory: `features/your_feature/`
3. Implement models, schemas, and service
4. Add API facade in `molecules/apis/`
5. Create HTTP endpoints in `organisms/api/v1/`

### Service Implementation

Choose between simple and complex services:

**Simple Service (80% of cases):**
- Only needs database access
- Direct instantiation
- No factory needed

**Complex Service (20% of cases):**
- Needs external APIs or cache
- Factory pattern with DI
- Cached instances

### Testing Strategy

```bash
# Run all tests
pytest

# Test specific feature
pytest tests/features/your_feature

# With coverage
pytest --cov=app --cov-report=html
```

## Code Quality

### Python Standards

```bash
# Format code
black .
ruff check --fix .

# Type checking
mypy .
```

### Import Rules

✅ **Allowed**:
- Atoms ← Features ← Molecules ← Organisms
- Within same layer (carefully)

❌ **Forbidden**:
- Features → Features (use Molecules)
- Upward imports (Features → Molecules)
- Circular dependencies

## Common Patterns

### Event Publishing
```python
from app.atoms.events import publish_entity_created

# In service method
await publish_entity_created(
    entity_id=entity.id,
    entity_type="user",
    organization_id=entity.organization_id
)
```

### Permission Checks
```python
# Always in Molecules layer
@require_permission("read:users")
async def get_user(self, db, user_id, current_user):
    # Permission enforced by decorator
    service = UserService(db)
    return await service.get_by_id(user_id)
```

### Error Handling
```python
# Consistent error types
if not entity:
    raise NotFoundError(f"Entity {id} not found")

# Handled at interface layer
try:
    return await api.get(db, id, user)
except NotFoundError:
    raise HTTPException(404, "Not found")
```

## Architecture Decisions

See [Architecture Summary](../ARCHITECTURE_SUMMARY.md) for detailed patterns and decisions.