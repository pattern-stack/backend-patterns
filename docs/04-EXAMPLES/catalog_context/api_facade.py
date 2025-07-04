"""
Catalog API Facade - Handles all synchronous catalog operations.

This facade:
- Enforces permissions for all operations
- Orchestrates multiple features (metrics, tables, lineage)
- Publishes events for all state changes
- Uses private workflows for immediate sync operations
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.auth import require_permission
from app.atoms.events import (
    publish_catalog_metric_created,
    publish_catalog_metric_updated,
    publish_catalog_sync_started
)
from app.features.metrics import MetricService, MetricCreate, MetricUpdate, MetricFilter
from app.features.tables import TableService
from app.features.lineage import LineageService
from app.features.users import User

from .workflows.sync_metrics import QuickSyncWorkflow


class CatalogAPI:
    """
    API facade for catalog operations.
    
    Provides CRUD operations for catalog entities with proper permission
    checks and event publishing. Uses private workflows for immediate
    sync operations when needed.
    """
    
    # Metric Operations
    
    @require_permission("read:catalog")
    async def list_metrics(
        self,
        db: AsyncSession,
        filter: MetricFilter,
        user: User
    ) -> List[MetricResponse]:
        """List metrics with filtering."""
        # Simple service - direct instantiation
        service = MetricService(db)
        
        # Apply organization filter
        filter.organization_id = user.organization_id
        
        metrics = await service.list(filter)
        return [MetricResponse.model_validate(m) for m in metrics]
    
    @require_permission("write:catalog")
    async def create_metric(
        self,
        db: AsyncSession,
        data: MetricCreate,
        user: User,
        sync_immediately: bool = False
    ) -> MetricResponse:
        """
        Create metric with optional immediate sync.
        
        Args:
            sync_immediately: If True, runs a quick sync workflow
                            to pull latest definition from DBT
        """
        # Ensure same organization
        data.organization_id = user.organization_id
        
        # Create metric
        service = MetricService(db)
        metric = await service.create(data)
        
        # Publish event
        await publish_catalog_metric_created(
            metric_id=metric.id,
            name=metric.name,
            project_id=metric.project_id,
            organization_id=metric.organization_id,
            created_by=user.id
        )
        
        # Optional immediate sync using private workflow
        if sync_immediately:
            workflow = QuickSyncWorkflow()
            await workflow.execute(db, metric.project_id, user)
            
            # Refresh metric to get updated data
            metric = await service.get(metric.id)
        
        return MetricResponse.model_validate(metric)
    
    @require_permission("write:catalog")
    async def update_metric(
        self,
        db: AsyncSession,
        id: UUID,
        data: MetricUpdate,
        user: User
    ) -> MetricResponse:
        """Update metric definition."""
        service = MetricService(db)
        
        # Verify ownership
        existing = await service.get(id)
        if existing.organization_id != user.organization_id:
            raise PermissionError("Cannot update metric from different organization")
        
        metric = await service.update(id, data)
        
        # Publish event
        await publish_catalog_metric_updated(
            metric_id=metric.id,
            name=metric.name,
            changes=data.model_dump(exclude_unset=True),
            updated_by=user.id
        )
        
        return MetricResponse.model_validate(metric)
    
    # Table Operations
    
    @require_permission("read:catalog")
    async def list_tables(
        self,
        db: AsyncSession,
        project_id: UUID,
        user: User
    ) -> List[TableSummary]:
        """List tables in a project."""
        service = TableService(db)
        
        # Verify project access
        await self._verify_project_access(db, project_id, user)
        
        tables = await service.list_by_project(project_id)
        return [TableSummary.model_validate(t) for t in tables]
    
    # Lineage Operations
    
    @require_permission("read:catalog")
    async def get_metric_lineage(
        self,
        db: AsyncSession,
        metric_id: UUID,
        user: User,
        depth: int = 3
    ) -> LineageGraph:
        """Get upstream lineage for a metric."""
        # Verify metric access
        metric_service = MetricService(db)
        metric = await metric_service.get(metric_id)
        if metric.organization_id != user.organization_id:
            raise PermissionError("Cannot access metric from different organization")
        
        # Get lineage
        lineage_service = LineageService(db)
        graph = await lineage_service.get_upstream_lineage(metric_id, depth)
        
        return LineageGraph.model_validate(graph)
    
    # Combined Operations
    
    @require_permission("write:catalog")
    async def sync_project(
        self,
        db: AsyncSession,
        project_id: UUID,
        user: User,
        sync_type: str = "incremental"
    ) -> SyncResult:
        """
        Sync project catalog data.
        
        This is a lightweight operation that triggers the sync workflow
        and returns immediately. Use workflow facade for full refresh.
        """
        await self._verify_project_access(db, project_id, user)
        
        # Publish sync started event
        await publish_catalog_sync_started(
            project_id=project_id,
            sync_type=sync_type,
            initiated_by=user.id
        )
        
        # For incremental, use private workflow
        if sync_type == "incremental":
            workflow = QuickSyncWorkflow()
            result = await workflow.execute(db, project_id, user)
            return SyncResult(
                project_id=project_id,
                status="completed",
                metrics_synced=result.metrics_count,
                tables_synced=result.tables_count
            )
        
        # For full refresh, caller should use workflow facade
        return SyncResult(
            project_id=project_id,
            status="pending",
            message="Use CatalogWorkflows.refresh_full_catalog for full refresh"
        )
    
    # Helper Methods
    
    async def _verify_project_access(
        self,
        db: AsyncSession,
        project_id: UUID,
        user: User
    ) -> None:
        """Verify user has access to project."""
        # Implementation would check project ownership
        pass