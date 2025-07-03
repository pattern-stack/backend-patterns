# Backend Patterns - Examples

This directory contains complete implementation examples demonstrating the patterns described in Backend Patterns documentation.

## Catalog Context Example

The `catalog_context/` directory shows a full implementation of a Molecular Context following the v0.2.0 patterns.

### Structure

```
catalog_context/
├── __init__.py              # Context exports
├── api_facade.py            # Synchronous CRUD operations with permissions
├── workflow_facade.py       # Asynchronous workflow operations
├── events.py               # Event aggregation for the context
└── workflows/
    ├── __init__.py
    ├── sync_metrics.py      # Private workflow for quick sync
    ├── build_lineage.py     # Private workflow for lineage calculation
    └── public/
        ├── __init__.py
        ├── full_refresh.py  # Public workflow for complete refresh
        └── deep_lineage.py  # Public workflow for lineage analysis
```

### Key Patterns Demonstrated

1. **Dual Facade Pattern**
   - `api_facade.py`: Handles synchronous operations (CRUD)
   - `workflow_facade.py`: Handles asynchronous operations (long-running processes)

2. **Public vs Private Workflows**
   - Private workflows (`sync_metrics.py`) used internally by API facade
   - Public workflows exposed through workflow facade with clean APIs

3. **Event Aggregation**
   - `events.py` shows all events published by the context
   - Useful when extracting to microservice to understand event interface

4. **Permission Enforcement**
   - All operations in facades check permissions
   - Uses `@require_permission` decorator consistently

5. **Hybrid Dependency Injection**
   - Simple services (MetricService) use direct instantiation
   - Complex services (with external APIs) use factories

### Usage Examples

#### From Organisms Layer

```python
# In organisms/api/v1/catalog.py
from app.molecules.catalog_context import CatalogAPI, CatalogWorkflows

@router.post("/metrics")
async def create_metric(
    data: MetricCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Create a new metric with optional immediate sync."""
    api = CatalogAPI()
    return await api.create_metric(db, data, user, sync_immediately=True)

@router.post("/catalog/refresh")
async def refresh_catalog(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Trigger full catalog refresh workflow."""
    result = await CatalogWorkflows.refresh_full_catalog(
        db, user.organization_id, user
    )
    return {"status": "started", "workflow_id": result["id"]}
```

#### Direct Workflow Usage

```python
# For background tasks or scheduled jobs
from app.molecules.catalog_context import CatalogWorkflows

async def nightly_catalog_refresh():
    """Scheduled task to refresh all organization catalogs."""
    async with get_db_session() as db:
        orgs = await get_active_organizations(db)
        
        for org in orgs:
            system_user = await get_system_user(db, org.id)
            
            await CatalogWorkflows.refresh_full_catalog(
                db=db,
                organization_id=org.id,
                user=system_user,
                options={"parallel_projects": 5}
            )
```

### Evolution Path

This molecular context is designed to evolve:

1. **Current State**: Part of monolith, organized in context
2. **Growing Complexity**: Add more workflows, expand facades
3. **Team Ownership**: Dedicated team owns catalog context
4. **Extraction Ready**: Clear boundaries for microservice extraction
5. **Microservice**: Deploy as separate service with same structure

### Testing Strategy

```python
# Test API facade with mocked services
async def test_create_metric_with_sync():
    db = create_test_db()
    user = create_test_user()
    api = CatalogAPI()
    
    # Test metric creation
    metric = await api.create_metric(
        db, 
        MetricCreate(name="revenue", calculation="sum(amount)"),
        user,
        sync_immediately=True
    )
    
    assert metric.name == "revenue"
    # Verify sync workflow was called

# Test workflow facade with real dependencies
async def test_full_catalog_refresh():
    # This would be an integration test
    result = await CatalogWorkflows.refresh_full_catalog(
        test_db, test_org_id, test_user
    )
    
    assert result["status"] == "completed"
    assert result["statistics"]["projects_synced"] > 0
```

## Adding Your Own Examples

When creating new examples:

1. **Follow the Pattern**: Use the catalog context as a template
2. **Document Clearly**: Add docstrings explaining the patterns
3. **Show Evolution**: Demonstrate how it can grow
4. **Include Tests**: Show testing strategies
5. **Real-World Focus**: Base on actual use cases

Remember: Examples should teach the philosophy, not just show code.