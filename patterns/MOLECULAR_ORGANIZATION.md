---
tags: [patterns, molecules, organization, facades]
aliases: ["Molecular Organization", "Facade Organization", "Context vs Standalone"]
created: 2024-01-02
---

# Molecular Organization Patterns

> [!important] Key Decision
> Not all facades need contexts. Start simple with standalone facades,
> evolve to contexts when orchestration complexity emerges.

## The Hybrid Approach

Following our pragmatic philosophy, we use a hybrid approach for organizing the Molecules layer:

1. **Standalone Facades** - Simple CRUD operations
2. **Molecular Contexts** - Complex orchestration domains
3. **Standalone Workflows** - Rare system-level workflows

## Organization Structure

```
molecules/
├── apis/                    # Simple standalone facades
│   ├── __init__.py
│   ├── user_api.py         # Standalone - simple CRUD
│   ├── project_api.py      # Standalone - simple CRUD
│   └── table_api.py        # May migrate to context later
├── catalog_context/         # Complex orchestration context
│   ├── __init__.py
│   ├── api_facade.py       # Orchestrated operations
│   ├── workflow_facade.py  # Async workflows
│   └── events.py          # Aggregated events
├── sync_context/           # Another context
└── workflows/              # Standalone workflows (rare)
    └── daily_cleanup.py    # System-level workflow
```

## When to Use What

### Standalone Facades (80% of cases)

Use standalone facades when:
- ✅ Simple CRUD operations
- ✅ Single feature focus
- ✅ No orchestration needed
- ✅ Clear ownership by one team

Example:
```python
# molecules/apis/user_api.py
class UserAPI:
    """Simple standalone facade for user operations."""
    
    @require_permission("write:users")
    async def create(self, db: AsyncSession, data: UserCreate, user: User):
        service = UserService(db)
        result = await service.create(data)
        
        # Still publishes events!
        await publish_user_created(
            user_id=result.id,
            created_by=user.id,
            organization_id=user.organization_id
        )
        
        return UserResponse.model_validate(result)
```

### Molecular Contexts (20% of cases)

Create a molecular context when:
- ✅ Multiple related workflows
- ✅ Cross-feature orchestration
- ✅ Shared ownership across teams
- ✅ Preparing for microservice extraction

Example:
```python
# molecules/catalog_context/api_facade.py
class CatalogAPI:
    """Context facade for catalog orchestration."""
    
    async def create_metric_with_lineage(
        self, 
        db: AsyncSession,
        data: MetricCreateWithLineage,
        user: User
    ):
        """Complex operation orchestrating multiple features."""
        # Create metric
        metric = await self._create_metric(db, data.metric)
        
        # Update lineage graph
        await self._update_lineage(db, metric.id, data.dependencies)
        
        # Trigger sync workflow
        sync_workflow = SyncMetricsWorkflow()
        await sync_workflow.execute(db, metric.project_id)
        
        # Publish aggregated event
        await publish_catalog_metric_created_with_lineage(
            metric_id=metric.id,
            dependency_count=len(data.dependencies),
            organization_id=user.organization_id
        )
        
        return CatalogMetricResponse.model_validate(metric)
```

## The Universal Rule: Events Everywhere

**EVERY molecule operation publishes events**, regardless of organization:

```python
# Standalone facade - publishes events
await publish_user_created(...)

# Context facade - publishes events  
await publish_catalog_metric_created(...)

# Workflow - publishes events
await publish_workflow_completed(...)
```

## Client Access Pattern

Clients (HTTP, CLI, MCP) **ONLY** access features through molecules:

```mermaid
graph TD
    A[HTTP Endpoint] --> B[Molecule Layer]
    C[CLI Command] --> B
    D[MCP Tool] --> B
    
    B --> E[Feature Services]
    
    B -.-> F[Events Published]
    
    style B fill:#9f9,stroke:#333,stroke-width:2px
```

This ensures:
- ✅ Permissions always checked
- ✅ Events always published
- ✅ Operations always tracked
- ✅ Features never directly exposed

## Evolution Patterns

### From Standalone to Context

When a standalone facade needs orchestration:

```python
# BEFORE: molecules/apis/table_api.py
class TableAPI:
    async def create(self, db, data, user):
        # Simple table creation
        service = TableService(db)
        return await service.create(data)

# AFTER: Absorbed into molecules/catalog_context/api_facade.py
class CatalogAPI:
    async def create_table_with_profiling(self, db, data, user):
        # Now orchestrates table creation with:
        # - Automatic profiling
        # - Lineage tracking
        # - Metric updates
        # - Cache invalidation
```

### From Context to Microservice

When a context is ready for extraction:

1. Context folder → Service root
2. API facade → HTTP endpoints
3. Workflow facade → Job queue endpoints
4. Events → Message queue publishers

## Migration Guidelines

### When to Migrate Standalone → Context

Consider migration when:
- Multiple facades work with same data
- Cross-facade workflows emerge
- Team boundaries become unclear
- Performance requires colocated logic

### When to Extract Context → Microservice

Consider extraction when:
- Context has 5+ facades/workflows
- Different scaling requirements
- Independent deployment needs
- Clear bounded context emerges

## Best Practices

### Do's ✅
- Start with standalone facades
- Publish events from every operation
- Group only when orchestration emerges
- Keep contexts focused on one domain
- Plan for microservice extraction

### Don'ts ❌
- Don't create contexts preemptively
- Don't mix unrelated facades in contexts
- Don't skip event publishing
- Don't expose features directly
- Don't over-organize simple CRUD

## Examples by Type

### Standalone Facades
- `UserAPI` - User CRUD operations
- `ProjectAPI` - Project management
- `ConnectionAPI` - Connection credentials

### Molecular Contexts
- `CatalogContext` - Metrics, tables, lineage
- `SyncContext` - External synchronization
- `ReportingContext` - Report generation
- `AnalyticsContext` - Usage analytics

### System Workflows
- `DailyCleanup` - Maintenance tasks
- `HealthCheck` - System monitoring

## Summary

The molecular organization pattern gives us:
- **Flexibility** - Start simple, evolve as needed
- **Consistency** - Everything publishes events
- **Clarity** - Clear client access patterns
- **Scalability** - Path to microservices

Remember: **Start with standalone facades, evolve to contexts only when complexity emerges.**