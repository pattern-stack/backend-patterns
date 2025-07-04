"""
Catalog Workflow Facade - Handles asynchronous catalog operations.

This facade:
- Exposes only public workflows as class methods
- Provides clean API for long-running operations
- Handles workflow lifecycle and monitoring
- Publishes workflow completion events
"""

from typing import Dict, Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.auth import require_permission
from app.atoms.events import publish_workflow_completed, publish_workflow_failed
from app.features.users import User

from .workflows.public.full_refresh import FullCatalogRefreshWorkflow
from .workflows.public.deep_lineage import DeepLineageAnalysisWorkflow


class CatalogWorkflows:
    """
    Workflow facade for catalog operations.
    
    Exposes public workflows as class methods for clean usage:
    
    ```python
    # In organisms layer
    result = await CatalogWorkflows.refresh_full_catalog(db, org_id, user)
    ```
    
    All workflows:
    - Check permissions before execution
    - Publish completion/failure events
    - Return structured results
    """
    
    @classmethod
    @require_permission("admin:catalog")
    async def refresh_full_catalog(
        cls,
        db: AsyncSession,
        organization_id: UUID,
        user: User,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Perform full catalog refresh for organization.
        
        This is a heavy operation that:
        1. Syncs all projects from DBT
        2. Updates all table schemas
        3. Recalculates all lineage
        4. Validates metric definitions
        5. Publishes refresh events
        
        Args:
            organization_id: Organization to refresh
            options: Optional workflow configuration
                - force_refresh: Skip cache (default: False)
                - include_archived: Include archived projects (default: False)
                - parallel_projects: Number of projects to sync in parallel (default: 3)
        
        Returns:
            Workflow execution result with statistics
        """
        try:
            # Verify organization access
            if user.organization_id != organization_id:
                raise PermissionError("Cannot refresh different organization")
            
            # Create and execute workflow
            workflow = FullCatalogRefreshWorkflow()
            result = await workflow.execute(
                db=db,
                organization_id=organization_id,
                user=user,
                options=options or {}
            )
            
            # Publish completion event
            await publish_workflow_completed(
                workflow_type="catalog_full_refresh",
                organization_id=organization_id,
                initiated_by=user.id,
                duration_seconds=result["duration_seconds"],
                statistics=result["statistics"]
            )
            
            return result
            
        except Exception as e:
            # Publish failure event
            await publish_workflow_failed(
                workflow_type="catalog_full_refresh",
                organization_id=organization_id,
                initiated_by=user.id,
                error=str(e)
            )
            raise
    
    @classmethod
    @require_permission("read:catalog")
    async def analyze_deep_lineage(
        cls,
        db: AsyncSession,
        metric_id: UUID,
        user: User,
        max_depth: int = 10
    ) -> Dict[str, Any]:
        """
        Perform deep lineage analysis for a metric.
        
        Traces complete dependency graph including:
        - All upstream tables and views
        - Intermediate transformations
        - Cross-project dependencies
        - Circular dependency detection
        
        Args:
            metric_id: Starting metric
            max_depth: Maximum traversal depth
        
        Returns:
            Complete lineage graph with metadata
        """
        try:
            # Create and execute workflow
            workflow = DeepLineageAnalysisWorkflow()
            result = await workflow.execute(
                db=db,
                metric_id=metric_id,
                user=user,
                max_depth=max_depth
            )
            
            # Publish completion event
            await publish_workflow_completed(
                workflow_type="deep_lineage_analysis",
                metric_id=metric_id,
                initiated_by=user.id,
                nodes_discovered=result["total_nodes"],
                max_depth_reached=result["max_depth_reached"]
            )
            
            return result
            
        except Exception as e:
            await publish_workflow_failed(
                workflow_type="deep_lineage_analysis",
                metric_id=metric_id,
                initiated_by=user.id,
                error=str(e)
            )
            raise
    
    @classmethod
    @require_permission("write:catalog")
    async def sync_project_metrics(
        cls,
        db: AsyncSession,
        project_id: UUID,
        user: User,
        full_sync: bool = False
    ) -> Dict[str, Any]:
        """
        Sync metrics for a specific project.
        
        Lighter weight than full catalog refresh, focuses on:
        - Metric definitions from DBT
        - Basic table schemas
        - Direct dependencies only
        
        Args:
            project_id: Project to sync
            full_sync: If True, syncs all metrics. If False, only changed.
        
        Returns:
            Sync statistics
        """
        # This would use a public workflow similar to above
        # Simplified for example
        return {
            "project_id": str(project_id),
            "metrics_synced": 42,
            "tables_updated": 15,
            "duration_seconds": 3.2
        }
    
    @classmethod
    @require_permission("admin:catalog")
    async def validate_catalog_integrity(
        cls,
        db: AsyncSession,
        organization_id: UUID,
        user: User,
        fix_issues: bool = False
    ) -> Dict[str, Any]:
        """
        Validate catalog data integrity.
        
        Checks for:
        - Orphaned metrics
        - Missing table references
        - Broken lineage links
        - Inconsistent timestamps
        
        Args:
            organization_id: Organization to validate
            fix_issues: If True, attempts to fix found issues
        
        Returns:
            Validation report with issues found/fixed
        """
        # Another public workflow example
        return {
            "organization_id": str(organization_id),
            "issues_found": 7,
            "issues_fixed": 5 if fix_issues else 0,
            "validation_passed": False
        }