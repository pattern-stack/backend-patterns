---
tags: [architecture, core, summary]
aliases: ["Architecture Overview", "System Design"]
created: 2024-01-01
---

# Architecture Summary

## Core Principles

> [!info] Quick Navigation
> - [[THE_ATOMIC_VISION|Architecture Vision & Philosophy]]
> - [[MOLECULAR_CONTEXTS_STORY|Why Molecular Contexts?]]
> - [[atomic-architecture-guide|Full Architecture Guide]]
> - [[FEATURE_MODULE_TEMPLATE_V2|Build a Feature]]

Backend Patterns follows **Atomic Architecture** - a four-layer pattern that enforces clean boundaries and unidirectional dependencies, designed to scale naturally from monoliths to microservices.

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

### 3. Molecules - Orchestration (Updated v0.2.0)
- **Purpose**: Coordinate features and enforce permissions
- **Contains**: API facades, workflow facades, and molecular contexts
- **Example**: `molecules/apis/user_api.py` or `molecules/catalog_context/`
- **Rule**: All permission checks and event publishing happen here

#### Molecular Organization (NEW in v0.2.0)
Molecules follow a hybrid organization pattern:

**Standalone Facades (80%)**:
- Simple CRUD operations in `molecules/apis/`
- Single feature focus
- Still publish events

**Molecular Contexts (20%)**:
- Complex orchestration in dedicated folders
- Group related facades and workflows
- Path to microservice extraction

See [[MOLECULAR_ORGANIZATION|Molecular Organization Pattern]] for details.

Example structure:
```
molecules/
└── catalog_context/
    ├── api_facade.py        # CRUD operations
    ├── workflow_facade.py   # Async processes
    └── workflows/
        ├── sync_metrics.py  # Private
        └── public/
            └── full_refresh.py  # Public
```

See [[MOLECULAR_CONTEXTS|Molecular Contexts Pattern]] for details.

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

### Event Publishing (Updated v0.2.0)
**Every molecule operation publishes events**:
```python
# Standalone facade
await publish_user_created(user_id=user.id, ...)

# Context facade  
await publish_catalog_metric_created(metric_id=metric.id, ...)

# Workflow completion
await publish_workflow_completed(workflow="sync", ...)
```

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
- Or create a Molecular Context if complexity warrants it

**Q: Where do validations go?**
- Generic (email format) → atoms/validators
- Business rules → feature service methods

**Q: Simple or Complex Service?**
- Only needs DB → Simple (direct instantiation)
- Needs external APIs/cache → Complex (use factory)
- See [[DEPENDENCY_INJECTION_HYBRID|Hybrid DI Guide]]

**Q: How to handle events?**
- Use global event publishers from `atoms/events`
- Every molecule operation must publish events
- No injection needed - just import and call
- See [[EVENT_SYSTEM_GLOBAL|Global Events Guide]]

**Q: Standalone facade or Molecular Context?**
- Simple CRUD → Standalone facade in `molecules/apis/`
- Complex orchestration → Create a Molecular Context
- Start simple, evolve as needed
- See [[MOLECULAR_ORGANIZATION|Molecular Organization Pattern]]

**Q: How to organize workflows?**
- Group related workflows in Molecular Contexts
- Private workflows stay internal to context
- Public workflows exposed via workflow facade
- See [[WORKFLOW_PATTERNS|Workflow Patterns Guide]]

## Scaling Path

The architecture naturally scales:

1. **Monolith** → All layers in one codebase
2. **Modular Monolith** → Molecular Contexts define boundaries
3. **Microservices** → Extract contexts as services
4. **Service Network** → Multiple services sharing Atoms

See [[SCALING_WITH_ATOMIC|Scaling Guide]] for migration strategies.