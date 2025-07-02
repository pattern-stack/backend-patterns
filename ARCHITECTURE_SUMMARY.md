---
tags: [architecture, core, summary]
aliases: ["Architecture Overview", "System Design"]
created: 2024-01-01
---

# Architecture Summary

## Core Principles

> [!info] Quick Navigation
> - [[atomic-architecture-guide|Full Architecture Guide]]
> - [[MVP_ARCHITECTURE_PLAN|MVP Implementation]]
> - [[FEATURE_MODULE_TEMPLATE|Build a Feature]]

SemanticLayers follows **Atomic Architecture** - a four-layer pattern that enforces clean boundaries and unidirectional dependencies.

```
Organisms (Interface Layer)
    ↓
Molecules (Orchestration Layer)  
    ↓
Features (Domain Layer)
    ↓
Atoms (Foundation Layer)
```

## Layer Responsibilities

### 1. Atoms - Shared Foundation
- **Purpose**: Reusable utilities and infrastructure
- **Contains**: Database config, auth, validators, external API clients
- **Example**: `atoms/integrations/dbt_client.py`

### 2. Features - Business Domains  
- **Purpose**: Core business logic for single domains
- **Contains**: Models, schemas, services with business rules
- **Example**: `features/metrics/service.py`
- **Rule**: Features cannot import from each other

### 3. Molecules - Orchestration
- **Purpose**: Coordinate features and enforce permissions
- **Contains**: API facades (with permissions), workflows (multi-feature)
- **Example**: `molecules/apis/catalog_api.py`
- **Rule**: All permission checks happen here

### 4. Organisms - User Interfaces
- **Purpose**: Thin interface adapters
- **Contains**: HTTP endpoints, CLI commands, MCP tools
- **Example**: `organisms/api/v1/metrics.py`
- **Rule**: Minimal logic, just parameter handling

## Key Patterns

### Dependency Injection (Hybrid Approach)

**Simple Services (80%)** - Direct instantiation:
```python
# Service definition - DB only
class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db

# Usage - no factory needed
api = UserAPI()
service = UserService(db)
user = await service.create(data)
```

**Complex Services (20%)** - Factory pattern:
```python
# Service with external dependencies
class SyncService:
    def __init__(self, dbt_client: DBTClient, cache: Redis):
        self.dbt_client = dbt_client
        self.cache = cache

# Factory with dependencies
@lru_cache
def get_sync_service():
    return SyncService(
        dbt_client=get_dbt_client(),
        cache=get_redis()
    )
```

### Standard Feature Structure
```
features/metrics/
├── models.py          # SQLAlchemy models
├── schemas/           # Pydantic schemas
│   ├── input.py      # Create, Update, Filter
│   ├── internal.py   # InDB representation
│   ├── output.py     # Response, Summary, Reference
│   └── specialized.py # Feature-specific
└── service.py        # Business logic + data access
```

### Schema Categories
- **Input**: User-provided data (Create, Update, Filter)
- **Internal**: Database representation (InDB)
- **Output**: API responses (Response, Summary, Reference)
- **Specialized**: Feature-specific (Stats, BulkOps)

## Import Rules

✅ **Allowed**:
- Atoms ← Features ← Molecules ← Organisms
- Within same layer (carefully)

❌ **Forbidden**:
- Features → Features (use Molecules)
- Upward imports (Features → Molecules)
- Circular dependencies

## Common Decisions

> [!tip] Need more detail?
> See [[atomic-architecture-quick-reference|Quick Reference]] for complete decision trees

**Q: Where does X belong?**
- Shared utility → Atoms
- Business logic → Features  
- Multi-feature orchestration → Molecules/workflows
- Permission checks → Molecules/apis
- HTTP handling → Organisms

**Q: How to handle cross-feature operations?**
- Create a workflow in Molecules that coordinates both features

**Q: Where do validations go?**
- Generic (email format) → atoms/validators
- Business rules → feature service methods

**Q: Simple or Complex Service?**
- Only needs DB → Simple (direct instantiation)
- Needs external APIs/cache → Complex (use factory)
- See [[DEPENDENCY_INJECTION_HYBRID|Hybrid DI Guide]]

**Q: How to handle events?**
- Use global event publishers from `atoms/events`
- No injection needed - just import and call
- See [[EVENT_SYSTEM_GLOBAL|Global Events Guide]]