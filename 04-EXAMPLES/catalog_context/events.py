"""
Catalog Context Events - Event aggregation for catalog operations.

This module aggregates all events published by the catalog context,
providing a central place to understand the context's event interface.
This is especially useful when extracting to a microservice.
"""

from typing import Dict, Any
from uuid import UUID
from datetime import datetime

from app.atoms.events import Event, publish_event


# Metric Events

async def publish_catalog_metric_created(
    metric_id: UUID,
    name: str,
    project_id: UUID,
    organization_id: UUID,
    created_by: UUID
) -> None:
    """Published when a new metric is created in the catalog."""
    await publish_event(Event(
        type="catalog.metric.created",
        source="catalog_context",
        data={
            "metric_id": str(metric_id),
            "name": name,
            "project_id": str(project_id),
            "organization_id": str(organization_id),
            "created_by": str(created_by),
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


async def publish_catalog_metric_updated(
    metric_id: UUID,
    name: str,
    changes: Dict[str, Any],
    updated_by: UUID
) -> None:
    """Published when a metric is updated."""
    await publish_event(Event(
        type="catalog.metric.updated",
        source="catalog_context",
        data={
            "metric_id": str(metric_id),
            "name": name,
            "changes": changes,
            "updated_by": str(updated_by),
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


# Sync Events

async def publish_catalog_sync_started(
    project_id: UUID,
    sync_type: str,
    initiated_by: UUID
) -> None:
    """Published when catalog sync begins."""
    await publish_event(Event(
        type="catalog.sync.started",
        source="catalog_context",
        data={
            "project_id": str(project_id),
            "sync_type": sync_type,
            "initiated_by": str(initiated_by),
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


async def publish_catalog_sync_completed(
    project_id: UUID,
    sync_type: str,
    metrics_synced: int,
    tables_synced: int,
    duration_seconds: float
) -> None:
    """Published when catalog sync completes successfully."""
    await publish_event(Event(
        type="catalog.sync.completed",
        source="catalog_context",
        data={
            "project_id": str(project_id),
            "sync_type": sync_type,
            "metrics_synced": metrics_synced,
            "tables_synced": tables_synced,
            "duration_seconds": duration_seconds,
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


# Workflow Events

async def publish_catalog_refresh_started(
    organization_id: UUID,
    initiated_by: UUID,
    options: Dict[str, Any]
) -> None:
    """Published when full catalog refresh starts."""
    await publish_event(Event(
        type="catalog.refresh.started",
        source="catalog_context",
        data={
            "organization_id": str(organization_id),
            "initiated_by": str(initiated_by),
            "options": options,
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


async def publish_catalog_refresh_completed(
    organization_id: UUID,
    statistics: Dict[str, int],
    duration_seconds: float
) -> None:
    """Published when full catalog refresh completes."""
    await publish_event(Event(
        type="catalog.refresh.completed",
        source="catalog_context",
        data={
            "organization_id": str(organization_id),
            "statistics": statistics,
            "duration_seconds": duration_seconds,
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


# Lineage Events

async def publish_lineage_calculated(
    metric_id: UUID,
    nodes_discovered: int,
    max_depth_reached: int
) -> None:
    """Published when lineage calculation completes."""
    await publish_event(Event(
        type="catalog.lineage.calculated",
        source="catalog_context",
        data={
            "metric_id": str(metric_id),
            "nodes_discovered": nodes_discovered,
            "max_depth_reached": max_depth_reached,
            "timestamp": datetime.utcnow().isoformat()
        }
    ))


# Error Events

async def publish_catalog_error(
    operation: str,
    entity_type: str,
    entity_id: UUID,
    error: str,
    context: Dict[str, Any]
) -> None:
    """Published when a catalog operation fails."""
    await publish_event(Event(
        type="catalog.error",
        source="catalog_context",
        data={
            "operation": operation,
            "entity_type": entity_type,
            "entity_id": str(entity_id),
            "error": error,
            "context": context,
            "timestamp": datetime.utcnow().isoformat()
        }
    ))