"""
Quick Sync Workflow - Private workflow for immediate metric synchronization.

This is a private workflow used internally by the catalog context for
quick synchronization operations. It's not exposed through the workflow
facade but can be used directly by the API facade.
"""

from typing import Dict, Any, List
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.integrations import get_dbt_client
from app.features.metrics import MetricService
from app.features.projects import ProjectService
from app.features.users import User


class QuickSyncWorkflow:
    """
    Private workflow for quick metric synchronization.
    
    Used by API facade when immediate sync is needed after
    creating or updating metrics. Lighter weight than full
    catalog refresh.
    """
    
    def __init__(self):
        self.dbt_client = get_dbt_client()
    
    async def execute(
        self,
        db: AsyncSession,
        project_id: UUID,
        user: User,
        metric_names: List[str] = None
    ) -> Dict[str, Any]:
        """
        Execute quick sync for specific metrics.
        
        Args:
            project_id: Project to sync from
            metric_names: Specific metrics to sync. If None, syncs all.
        
        Returns:
            Sync results with counts
        """
        start_time = datetime.utcnow()
        
        # Get project details
        project_service = ProjectService(db)
        project = await project_service.get(project_id)
        
        if project.organization_id != user.organization_id:
            raise PermissionError("Cannot sync project from different organization")
        
        # Fetch metrics from DBT
        dbt_metrics = await self.dbt_client.get_metrics(
            project.dbt_project_id,
            metric_names=metric_names
        )
        
        # Update local metrics
        metric_service = MetricService(db)
        metrics_updated = 0
        metrics_created = 0
        
        for dbt_metric in dbt_metrics:
            existing = await metric_service.get_by_name(
                project_id,
                dbt_metric["name"]
            )
            
            if existing:
                # Update existing metric
                await metric_service.update_from_dbt(existing.id, dbt_metric)
                metrics_updated += 1
            else:
                # Create new metric
                await metric_service.create_from_dbt(project_id, dbt_metric)
                metrics_created += 1
        
        # Calculate duration
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        return {
            "project_id": str(project_id),
            "metrics_created": metrics_created,
            "metrics_updated": metrics_updated,
            "metrics_total": len(dbt_metrics),
            "duration_seconds": duration,
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def sync_single_metric(
        self,
        db: AsyncSession,
        metric_id: UUID,
        user: User
    ) -> Dict[str, Any]:
        """
        Sync a single metric by ID.
        
        Useful for refreshing after manual edits.
        """
        metric_service = MetricService(db)
        metric = await metric_service.get(metric_id)
        
        if metric.organization_id != user.organization_id:
            raise PermissionError("Cannot sync metric from different organization")
        
        # Sync just this metric
        return await self.execute(
            db=db,
            project_id=metric.project_id,
            user=user,
            metric_names=[metric.name]
        )