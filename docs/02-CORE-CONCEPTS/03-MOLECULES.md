# Molecules - The Orchestration Layer

Molecules orchestrate features, enforce permissions, and manage workflows. They're the bridges between your isolated features.

## 🎯 Core Principle: Every Molecule Operation Publishes Events

**IMPORTANT**: Every molecule operation that changes state MUST publish domain-pure events. These events are the foundation of your analytics system - they capture business activities as they happen, creating a real-time stream of domain knowledge that powers both operational systems and analytics.

```python
# Every state change = Event published
await create_user()     → publishes UserCreated
await update_metric()   → publishes MetricUpdated  
await sync_catalog()    → publishes CatalogSynced
```

This isn't just about tracking - it's about building a comprehensive understanding of your system's behavior. See [Domain-Driven Events](../03-KEY-PATTERNS/10-DOMAIN-DRIVEN-EVENTS.md) for the complete pattern.

## What Are Molecules?

If features are buildings, molecules are the infrastructure connecting them - roads, bridges, traffic controllers. They coordinate without coupling.

### Molecule Types

```
molecules/
├── apis/                    # Simple CRUD facades
│   ├── user_api.py         # Single-feature APIs
│   ├── project_api.py
│   └── billing_api.py
├── catalog_context/         # Molecular Context (complex orchestration)
│   ├── api_facade.py       # Context's CRUD operations
│   ├── workflow_facade.py  # Async workflows
│   └── workflows/          # Private and public workflows
└── sync_context/           # Another context
    ├── api_facade.py
    └── workflows/
```

## Two Organization Patterns

### 1. Standalone Facades (80% - Simple CRUD)

For straightforward operations on single features:

```python
# molecules/apis/user_api.py
from app.atoms.auth import require_permission
from app.atoms.events import publish_user_created
from app.features.users import UserService, UserCreate

class UserAPI:
    """Simple API facade for user operations."""
    
    @require_permission("read:users")
    async def list(self, db, filter, user):
        """List users with permission check."""
        service = UserService(db)
        return await service.list(filter)
    
    @require_permission("write:users")
    async def create(self, db, data: UserCreate, user):
        """Create user with permission check and event."""
        # Ensure same organization
        data.organization_id = user.organization_id
        
        # Create user
        service = UserService(db)
        new_user = await service.create(data)
        
        # Publish event
        await publish_user_created(
            user_id=new_user.id,
            email=new_user.email,
            organization_id=new_user.organization_id
        )
        
        return new_user
```

### 2. Molecular Contexts (20% - Complex Orchestration)

When you have related facades and workflows that belong together:

```python
# molecules/catalog_context/api_facade.py
class CatalogAPI:
    """API facade for catalog operations."""
    
    @require_permission("write:catalog")
    async def create_metric_with_sync(self, db, data, user):
        """Create metric and immediately sync from DBT."""
        # Uses multiple features
        metric_service = MetricService(db)
        metric = await metric_service.create(data)
        
        # Uses private workflow
        from .workflows.sync_metrics import QuickSyncWorkflow
        workflow = QuickSyncWorkflow()
        await workflow.execute(db, metric.project_id)
        
        return metric

# molecules/catalog_context/workflow_facade.py
class CatalogWorkflows:
    """Public workflows for catalog operations."""
    
    @classmethod
    @require_permission("admin:catalog")
    async def refresh_full_catalog(cls, db, org_id, user):
        """Complete catalog refresh - heavy operation."""
        from .workflows.public.full_refresh import FullRefreshWorkflow
        
        workflow = FullRefreshWorkflow()
        return await workflow.execute(db, org_id, user)
```

## Key Responsibilities

### 1. Permission Enforcement

ALL permission checks happen here:

```python
# ✅ GOOD - Permission in molecule
class ProjectAPI:
    @require_permission("write:projects")
    async def create(self, db, data, user):
        service = ProjectService(db)
        return await service.create(data)

# ❌ BAD - Permission in feature
class ProjectService:
    async def create(self, data, user):
        if not user.has_permission("write:projects"):  # NO!
            raise PermissionError()
```

### 2. Cross-Feature Orchestration

When operations span multiple features:

```python
# molecules/apis/onboarding_api.py
class OnboardingAPI:
    @require_permission("admin:organization")
    async def setup_new_customer(self, db, data, user):
        """Orchestrate multiple features for customer setup."""
        # Create organization
        org_service = OrganizationService(db)
        org = await org_service.create(data.organization)
        
        # Create first project
        project_service = ProjectService(db)
        project = await project_service.create({
            "name": "Default Project",
            "organization_id": org.id
        })
        
        # Setup billing
        billing_service = BillingService(db)
        subscription = await billing_service.create_trial(org.id)
        
        # Publish completion event
        await publish_customer_onboarded(
            organization_id=org.id,
            created_by=user.id
        )
        
        return {
            "organization": org,
            "project": project,
            "subscription": subscription
        }
```

### 3. Event Publishing

Every state change publishes events:

```python
class MetricAPI:
    async def update(self, db, id, data, user):
        service = MetricService(db)
        metric = await service.update(id, data)
        
        # Always publish events for state changes
        await publish_metric_updated(
            metric_id=metric.id,
            changes=data.dict(exclude_unset=True),
            updated_by=user.id
        )
        
        return metric
```

### 4. Data Transformation

Transform between internal and external representations:

```python
class UserAPI:
    async def get_profile(self, db, user_id, current_user):
        """Get user profile with computed fields."""
        user_service = UserService(db)
        stats_service = StatsService(db)
        
        user = await user_service.get(user_id)
        stats = await stats_service.get_user_stats(user_id)
        
        # Transform to response
        return UserProfileResponse(
            id=user.id,
            name=user.name,
            email=user.email,
            projects_count=stats.projects_count,
            last_active=stats.last_activity
        )
```

## Workflow Patterns

### Private Workflows (Internal to Context)

```python
# molecules/catalog_context/workflows/sync_metrics.py
class QuickSyncWorkflow:
    """Private workflow used by API facade."""
    
    async def execute(self, db, project_id, user):
        # Quick sync logic
        # Not exposed through workflow facade
```

### Public Workflows (Exposed via Facade)

```python
# molecules/catalog_context/workflows/public/full_refresh.py
class FullCatalogRefreshWorkflow:
    """Public workflow for complete refresh."""
    
    async def execute(self, db, org_id, user, options=None):
        # Heavy operation
        # Exposed through CatalogWorkflows facade
```

## Evolution: From Standalone to Context

### Start Simple
```
molecules/
└── apis/
    ├── metric_api.py
    ├── table_api.py
    └── lineage_api.py
```

### Natural Clustering Emerges
"These APIs work together and share workflows..."

### Extract Context
```
molecules/
├── apis/
│   └── # other simple APIs
└── catalog_context/
    ├── api_facade.py      # Combined metric/table/lineage APIs
    ├── workflow_facade.py # Catalog workflows
    └── workflows/
```

## Best Practices

### 1. Keep Facades Thin
```python
class UserAPI:
    async def create(self, db, data, user):
        # ✅ Thin orchestration
        service = UserService(db)
        new_user = await service.create(data)
        await publish_user_created(new_user.id)
        return new_user
        
        # ❌ Not business logic!
        if data.email.endswith("competitor.com"):
            raise ValueError("Competitor emails not allowed")
```

### 2. Consistent Permission Patterns
```python
# Always check permissions first
@require_permission("write:resource")
async def operation(self, db, data, user):
    # Then orchestrate
```

### 3. Transaction Boundaries
```python
class OrderAPI:
    async def place_order(self, db, data, user):
        async with db.begin():  # Transaction boundary in molecule
            # All service calls happen within transaction
            order = await order_service.create(data)
            await inventory_service.reserve_items(order.items)
            await payment_service.charge(order.total)
```

### 4. Clear Naming
- `UserAPI` for standalone facades
- `CatalogAPI` for context API facades
- `CatalogWorkflows` for context workflow facades

## What Doesn't Belong?

### ❌ Business Logic
```python
# This belongs in features!
def calculate_discount(order):
    if order.total > 100:
        return order.total * 0.1
```

### ❌ Direct Database Access
```python
# This belongs in features!
stmt = select(User).where(User.email == email)
```

### ❌ HTTP Handling
```python
# This belongs in organisms!
@router.get("/users/{id}")
async def get_user(id: UUID):
```

## Testing Molecules

Test orchestration and permissions:

```python
async def test_create_project_checks_permission():
    # Mock permission check to fail
    with mock_permission("write:projects", returns=False):
        api = ProjectAPI()
        
        with pytest.raises(PermissionError):
            await api.create(db, data, user)

async def test_onboarding_orchestration():
    # Test that all services are called correctly
    api = OnboardingAPI()
    result = await api.setup_new_customer(db, data, admin_user)
    
    assert result["organization"].id is not None
    assert result["project"].organization_id == result["organization"].id
    assert result["subscription"].status == "trial"
```

## Summary

Molecules are your orchestration layer. They:
- **Enforce permissions** - Every operation checked
- **Orchestrate features** - Coordinate without coupling
- **Publish events** - Track all state changes
- **Transform data** - Internal to external representations

Next: [Organisms - The Interface Layer →](./04-ORGANISMS.md)