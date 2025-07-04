---
tags: [patterns, molecular-contexts, orchestration, molecules]
aliases: ["Molecular Contexts Pattern", "Orchestration Contexts", "Context Pattern"]
created: 2024-01-02
---

# Molecular Contexts Pattern

> [!info] Pattern Overview
> Molecular Contexts organize related orchestration logic (APIs and workflows) into cohesive units within the Molecules layer, providing clear boundaries for team ownership and future service extraction.

## The Problem

As applications grow, the molecules layer becomes cluttered:
- Workflows "hang out" without organization
- No clear ownership boundaries
- Difficult to find related orchestration logic
- Team coordination becomes challenging

## The Solution

**Molecular Contexts** group related facades and workflows into domain-focused units:

```
molecules/
├── catalog_context/          # Molecular Context
│   ├── __init__.py          
│   ├── api_facade.py        # Public API operations
│   ├── workflow_facade.py   # Public workflow operations
│   └── workflows/           # Internal workflows
│       ├── __init__.py
│       ├── sync_metrics.py  # Private workflow
│       └── public/          # Public workflows
│           └── full_refresh.py
└── billing_context/
    ├── api_facade.py
    ├── workflow_facade.py
    └── workflows/
```

## Core Concepts

### 1. Dual Facade Pattern

Each context exposes two facades:

**API Facade** - Synchronous operations:
- CRUD operations
- Permission checks
- Request/response patterns
- Direct feature orchestration

**Workflow Facade** - Asynchronous operations:
- Multi-step processes
- Background jobs
- Complex orchestration
- Long-running operations

### 2. Public vs Private Workflows

**Private Workflows**:
- Internal to the context
- Can change without notice
- Used by facades within context
- Not exposed externally

**Public Workflows**:
- Stable interfaces
- Exposed via workflow facade
- Versioned and documented
- Used across contexts

### 3. Context Boundaries

Contexts are bounded by:
- **Business Domain**: Related business capabilities
- **Team Ownership**: Who maintains this orchestration
- **Data Flow**: Features that transform data together
- **Future Services**: Natural microservice boundaries

## Implementation

### Directory Structure

```
molecules/
└── catalog_context/
    ├── __init__.py
    ├── api_facade.py           # API operations
    ├── workflow_facade.py      # Workflow operations  
    ├── workflows/
    │   ├── __init__.py
    │   ├── sync_metrics.py     # Private
    │   ├── build_lineage.py    # Private
    │   └── public/
    │       ├── __init__.py
    │       └── full_refresh.py # Public
    └── tests/
        ├── test_api_facade.py
        ├── test_workflow_facade.py
        └── test_workflows.py
```

### API Facade Implementation

```python
# molecules/catalog_context/api_facade.py
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.metrics import MetricService, MetricCreate, MetricUpdate
from app.features.tables import TableService
from app.molecules.auth import require_permission
from .workflows import QuickSyncWorkflow  # Private workflow

class CatalogAPI:
    """API facade for catalog operations.
    
    Handles synchronous operations with permission checks.
    Uses private workflows for immediate operations.
    """
    
    @require_permission("read:catalog")
    async def get_metric(
        self,
        db: AsyncSession,
        metric_id: UUID,
        user: User
    ) -> MetricResponse:
        """Get metric by ID with permission check."""
        service = MetricService(db)
        metric = await service.get(metric_id)
        
        # Verify user can access this metric
        await self._verify_access(db, metric, user)
        
        return MetricResponse.model_validate(metric)
    
    @require_permission("write:catalog") 
    async def create_metric_with_sync(
        self,
        db: AsyncSession,
        data: MetricCreate,
        user: User
    ) -> MetricResponse:
        """Create metric and trigger immediate sync."""
        # Set organization from user context
        data.organization_id = user.organization_id
        
        # Create metric
        service = MetricService(db)
        metric = await service.create(data)
        
        # Use private workflow for immediate sync
        workflow = QuickSyncWorkflow()
        await workflow.execute(db, metric.project_id)
        
        return MetricResponse.model_validate(metric)
    
    @require_permission("read:catalog")
    async def search_catalog(
        self,
        db: AsyncSession,
        query: str,
        user: User,
        limit: int = 50
    ) -> CatalogSearchResponse:
        """Search across metrics and tables."""
        # Orchestrate multiple feature services
        metric_service = MetricService(db)
        table_service = TableService(db)
        
        # Parallel search
        metrics = await metric_service.search(query, user.organization_id, limit)
        tables = await table_service.search(query, user.organization_id, limit) 
        
        return CatalogSearchResponse(
            metrics=[MetricSummary.model_validate(m) for m in metrics],
            tables=[TableSummary.model_validate(t) for t in tables],
            total_count=len(metrics) + len(tables)
        )
```

### Workflow Facade Implementation

```python
# molecules/catalog_context/workflow_facade.py
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.users import User
from app.molecules.auth import require_permission
from .workflows.public import FullCatalogRefreshWorkflow
from .workflows import SyncMetricsWorkflow, BuildLineageWorkflow

class CatalogWorkflows:
    """Public workflow facade for catalog operations.
    
    Exposes asynchronous operations as class methods.
    Handles permissions and context setup.
    """
    
    @classmethod
    @require_permission("execute:catalog_refresh")
    async def refresh_full_catalog(
        cls,
        db: AsyncSession,
        organization_id: UUID,
        user: User,
        options: RefreshOptions | None = None
    ) -> RefreshResult:
        """Execute full catalog refresh for organization."""
        # Public workflow - stable interface
        workflow = FullCatalogRefreshWorkflow()
        return await workflow.execute(
            db=db,
            organization_id=organization_id,
            initiated_by=user.id,
            options=options or RefreshOptions()
        )
    
    @classmethod
    @require_permission("execute:sync")
    async def sync_project_metrics(
        cls,
        db: AsyncSession,
        project_id: UUID,
        user: User
    ) -> SyncResult:
        """Sync metrics for specific project."""
        # Verify project access
        await cls._verify_project_access(db, project_id, user)
        
        # Use private workflow with public interface
        workflow = SyncMetricsWorkflow()
        return await workflow.execute(db, project_id)
    
    @classmethod  
    @require_permission("execute:lineage")
    async def build_lineage_graph(
        cls,
        db: AsyncSession,
        table_id: UUID,
        user: User,
        depth: int = 3
    ) -> LineageGraph:
        """Build lineage graph for table."""
        # Another private workflow exposed publicly
        workflow = BuildLineageWorkflow()
        return await workflow.execute(
            db=db,
            table_id=table_id,
            depth=depth,
            organization_id=user.organization_id
        )
    
    @staticmethod
    async def _verify_project_access(
        db: AsyncSession,
        project_id: UUID,
        user: User
    ) -> None:
        """Verify user has access to project."""
        # Implementation details...
```

### Private Workflow Example

```python
# molecules/catalog_context/workflows/sync_metrics.py
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.metrics import MetricService
from app.features.sync import SyncService
from app.atoms.events import publish_sync_started, publish_sync_completed

class SyncMetricsWorkflow:
    """Private workflow for syncing project metrics.
    
    Internal to catalog context - can change without notice.
    Orchestrates metric synchronization process.
    """
    
    async def execute(
        self,
        db: AsyncSession,
        project_id: UUID
    ) -> SyncResult:
        """Execute metric sync for project."""
        # Publish start event
        await publish_sync_started(
            project_id=project_id,
            sync_type="metrics"
        )
        
        try:
            # Get sync service (complex with external deps)
            sync_service = get_sync_service()
            
            # Fetch from external source
            external_metrics = await sync_service.fetch_metrics(project_id)
            
            # Update local metrics
            metric_service = MetricService(db)
            updated = 0
            created = 0
            
            for ext_metric in external_metrics:
                existing = await metric_service.find_by_external_id(
                    ext_metric.id
                )
                
                if existing:
                    await metric_service.update_from_external(
                        existing.id,
                        ext_metric
                    )
                    updated += 1
                else:
                    await metric_service.create_from_external(
                        ext_metric,
                        project_id
                    )
                    created += 1
            
            # Publish completion
            await publish_sync_completed(
                project_id=project_id,
                sync_type="metrics",
                created_count=created,
                updated_count=updated
            )
            
            return SyncResult(
                project_id=project_id,
                created=created,
                updated=updated,
                status="completed"
            )
            
        except Exception as e:
            await publish_sync_failed(
                project_id=project_id,
                sync_type="metrics",
                error=str(e)
            )
            raise
```

### Public Workflow Example

```python
# molecules/catalog_context/workflows/public/full_refresh.py
from uuid import UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.events import publish_refresh_started
from ..sync_metrics import SyncMetricsWorkflow
from ..build_lineage import BuildLineageWorkflow

class FullCatalogRefreshWorkflow:
    """Public workflow for complete catalog refresh.
    
    Stable interface - changes require versioning.
    Orchestrates multiple private workflows.
    """
    
    async def execute(
        self,
        db: AsyncSession,
        organization_id: UUID,
        initiated_by: UUID,
        options: RefreshOptions
    ) -> RefreshResult:
        """Execute full catalog refresh."""
        start_time = datetime.utcnow()
        
        # Create job record
        job_id = await self._create_job(
            db, 
            organization_id,
            initiated_by
        )
        
        # Publish start event
        await publish_refresh_started(
            job_id=job_id,
            organization_id=organization_id
        )
        
        try:
            # Get all projects for org
            projects = await self._get_org_projects(db, organization_id)
            
            # Sync metrics for each project
            sync_workflow = SyncMetricsWorkflow()
            for project in projects:
                if options.include_metrics:
                    await sync_workflow.execute(db, project.id)
            
            # Build lineage if requested
            if options.include_lineage:
                lineage_workflow = BuildLineageWorkflow()
                await lineage_workflow.build_all(db, organization_id)
            
            # Update job status
            await self._complete_job(db, job_id)
            
            return RefreshResult(
                job_id=job_id,
                status="completed",
                duration=(datetime.utcnow() - start_time).seconds,
                projects_synced=len(projects)
            )
            
        except Exception as e:
            await self._fail_job(db, job_id, str(e))
            raise
```

### Context Initialization

```python
# molecules/catalog_context/__init__.py
"""Catalog Context - Orchestration for metrics, tables, and lineage.

This context handles all catalog-related operations including:
- CRUD operations for catalog entities
- Synchronization with external sources
- Lineage calculation and visualization
- Catalog search and discovery

Public APIs:
- CatalogAPI: Synchronous operations
- CatalogWorkflows: Asynchronous workflows
"""

from .api_facade import CatalogAPI
from .workflow_facade import CatalogWorkflows

__all__ = ["CatalogAPI", "CatalogWorkflows"]
```

## Usage in Organisms

### HTTP Endpoint Example

```python
# organisms/api/v1/catalog.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_db, get_current_user
from app.molecules.catalog_context import CatalogAPI, CatalogWorkflows

router = APIRouter(prefix="/catalog", tags=["catalog"])

# Synchronous operation via API facade
@router.post("/metrics", response_model=MetricResponse)
async def create_metric(
    data: MetricCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Create new metric with immediate sync."""
    api = CatalogAPI()
    return await api.create_metric_with_sync(db, data, user)

# Asynchronous operation via workflow facade
@router.post("/refresh", response_model=RefreshJobResponse)
async def refresh_catalog(
    options: RefreshOptions = RefreshOptions(),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Trigger full catalog refresh."""
    result = await CatalogWorkflows.refresh_full_catalog(
        db=db,
        organization_id=user.organization_id,
        user=user,
        options=options
    )
    
    return RefreshJobResponse(
        job_id=result.job_id,
        status="started",
        estimated_duration=300  # seconds
    )
```

### CLI Command Example

```python
# organisms/cli/catalog.py
import asyncio
from app.molecules.catalog_context import CatalogWorkflows

@click.command()
@click.option("--org-id", required=True, type=click.UUID)
@click.option("--include-lineage", is_flag=True)
async def refresh_catalog(org_id: UUID, include_lineage: bool):
    """Refresh catalog for organization."""
    async with get_db_session() as db:
        # Get system user for CLI operations
        system_user = await get_system_user(db, org_id)
        
        options = RefreshOptions(
            include_metrics=True,
            include_lineage=include_lineage
        )
        
        result = await CatalogWorkflows.refresh_full_catalog(
            db=db,
            organization_id=org_id,
            user=system_user,
            options=options
        )
        
        click.echo(f"Refresh started: {result.job_id}")
```

## Testing Strategies

### Testing API Facades

```python
# molecules/catalog_context/tests/test_api_facade.py
import pytest
from unittest.mock import Mock, patch

@pytest.mark.asyncio
async def test_create_metric_with_sync(db_session, test_user):
    """Test metric creation triggers sync."""
    api = CatalogAPI()
    
    data = MetricCreate(
        name="Revenue",
        calculation="SUM(amount)"
    )
    
    with patch("app.molecules.catalog_context.workflows.QuickSyncWorkflow") as mock_workflow:
        result = await api.create_metric_with_sync(
            db_session,
            data,
            test_user
        )
        
        # Verify metric created
        assert result.name == "Revenue"
        
        # Verify sync triggered
        mock_workflow.return_value.execute.assert_called_once()
```

### Testing Workflow Facades

```python  
# molecules/catalog_context/tests/test_workflow_facade.py
@pytest.mark.asyncio
async def test_refresh_full_catalog(db_session, test_user):
    """Test full catalog refresh."""
    # Setup test data
    project = await create_test_project(db_session, test_user.organization_id)
    
    # Execute workflow
    result = await CatalogWorkflows.refresh_full_catalog(
        db=db_session,
        organization_id=test_user.organization_id,
        user=test_user
    )
    
    # Verify result
    assert result.status == "completed"
    assert result.projects_synced == 1
```

## Context Examples

### By Business Domain

| Context | Description | Features Orchestrated |
|---------|-------------|---------------------|
| `catalog_context` | Metadata management | metrics, tables, lineage |
| `billing_context` | Payment processing | subscriptions, invoices, payments |
| `auth_context` | Authentication/Authorization | users, organizations, permissions |
| `analytics_context` | Usage analytics | events, reports, insights |
| `sync_context` | External synchronization | connections, syncs, webhooks |

### By Team Ownership

| Context | Owning Team | Responsibilities |
|---------|------------|------------------|
| `catalog_context` | Data Platform Team | Catalog features and sync |
| `reporting_context` | Analytics Team | Reports and dashboards |
| `integration_context` | Integration Team | External APIs and webhooks |

## Migration Guide

### From Flat Structure to Contexts

**Before:**
```
molecules/
├── apis/
│   ├── metric_api.py
│   ├── table_api.py
│   └── lineage_api.py
├── workflows/
│   ├── sync_metrics.py
│   ├── sync_tables.py
│   └── build_lineage.py
```

**After:**
```
molecules/
└── catalog_context/
    ├── api_facade.py      # Combines metric, table, lineage APIs
    ├── workflow_facade.py # Public workflow interface
    └── workflows/         # Organized workflows
```

### Migration Steps

1. **Identify related orchestration logic**
   - Group by business domain
   - Consider team boundaries
   
2. **Create context structure**
   - Create context directory
   - Add `__init__.py` with description
   
3. **Consolidate API operations**
   - Combine related APIs into single facade
   - Maintain existing method signatures
   
4. **Organize workflows**
   - Move private workflows to context
   - Create workflow facade for public ones
   
5. **Update imports**
   - Update organism imports
   - Maintain backwards compatibility if needed

## Best Practices

### Do's ✅

- **Start with 2-3 contexts** - Don't over-organize initially
- **Align with teams** - Contexts should match team boundaries  
- **Keep facades thin** - Orchestration only, no business logic
- **Document public workflows** - They're your contract
- **Version public interfaces** - Plan for breaking changes

### Don'ts ❌

- **Don't create too many contexts** - Start simple
- **Don't mix concerns** - Each context has clear purpose
- **Don't expose private workflows** - Use facade pattern
- **Don't put business logic here** - That belongs in features

## Future Evolution

### As Monolith (Current)
- Contexts organize molecules layer
- Single codebase, multiple teams
- Clear ownership boundaries

### As Modular Monolith  
- Contexts become modules
- Can be separately deployed
- Share atom layer

### As Microservices
- Each context becomes a service
- Independent deployment
- Communicate via APIs

### Example Evolution

```
Year 1: Monolith
catalog_context → Part of main app

Year 2: Extraction  
catalog_context → Catalog microservice

Year 3: Scaling
Catalog microservice splits into:
- Metadata service (metrics, tables)
- Lineage service (graph processing)
- Sync service (external integrations)
```

## Summary

Molecular Contexts solve the workflow organization problem by:

1. **Grouping related orchestration** into domain-focused units
2. **Providing clear boundaries** for team ownership
3. **Separating public/private** workflows
4. **Creating natural extraction points** for microservices
5. **Maintaining clean interfaces** via dual facades

The pattern scales from small teams to large organizations, from monoliths to microservice networks, always keeping orchestration logic organized and discoverable.