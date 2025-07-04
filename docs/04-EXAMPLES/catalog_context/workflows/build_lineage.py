"""
Build Lineage Workflow - Private workflow for lineage calculation.

This private workflow handles the complex logic of building lineage
graphs from DBT models and Looker dependencies. Used internally by
the context for lineage operations.
"""

from typing import Dict, Any, Set, List
from uuid import UUID
from collections import deque

from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.integrations import get_dbt_client, get_looker_client
from app.features.metrics import MetricService
from app.features.tables import TableService
from app.features.lineage import LineageService, LineageNode


class BuildLineageWorkflow:
    """
    Private workflow for building lineage graphs.
    
    Handles the complex traversal of dependencies across:
    - DBT models and metrics
    - Database tables and views
    - Looker dashboards and looks
    """
    
    def __init__(self):
        self.dbt_client = get_dbt_client()
        self.looker_client = get_looker_client()
    
    async def execute(
        self,
        db: AsyncSession,
        start_node_id: UUID,
        node_type: str,
        direction: str = "upstream",
        max_depth: int = 5
    ) -> Dict[str, Any]:
        """
        Build lineage graph from starting node.
        
        Args:
            start_node_id: ID of starting metric/table
            node_type: Type of node (metric, table)
            direction: upstream or downstream
            max_depth: Maximum traversal depth
        
        Returns:
            Lineage graph with nodes and edges
        """
        visited = set()
        nodes = {}
        edges = []
        queue = deque([(start_node_id, node_type, 0)])
        
        lineage_service = LineageService(db)
        metric_service = MetricService(db)
        table_service = TableService(db)
        
        while queue:
            node_id, node_type, depth = queue.popleft()
            
            if depth > max_depth:
                continue
                
            if (node_id, node_type) in visited:
                continue
                
            visited.add((node_id, node_type))
            
            # Get node details
            if node_type == "metric":
                metric = await metric_service.get(node_id)
                nodes[str(node_id)] = {
                    "id": str(node_id),
                    "type": "metric",
                    "name": metric.name,
                    "calculation": metric.calculation,
                    "depth": depth
                }
                
                # Get dependencies from DBT
                deps = await self._get_metric_dependencies(metric)
                
            elif node_type == "table":
                table = await table_service.get(node_id)
                nodes[str(node_id)] = {
                    "id": str(node_id),
                    "type": "table",
                    "name": table.full_name,
                    "schema": table.schema_name,
                    "depth": depth
                }
                
                # Get dependencies from lineage service
                deps = await lineage_service.get_table_dependencies(node_id, direction)
            
            # Add dependencies to queue and create edges
            for dep in deps:
                if direction == "upstream":
                    edges.append({
                        "from": str(dep["id"]),
                        "to": str(node_id),
                        "type": dep.get("type", "depends_on")
                    })
                else:
                    edges.append({
                        "from": str(node_id),
                        "to": str(dep["id"]),
                        "type": dep.get("type", "used_by")
                    })
                
                if (dep["id"], dep["node_type"]) not in visited:
                    queue.append((dep["id"], dep["node_type"], depth + 1))
        
        return {
            "nodes": list(nodes.values()),
            "edges": edges,
            "total_nodes": len(nodes),
            "max_depth_reached": max(n["depth"] for n in nodes.values()) if nodes else 0,
            "direction": direction,
            "start_node": {
                "id": str(start_node_id),
                "type": node_type
            }
        }
    
    async def _get_metric_dependencies(
        self,
        metric: Any
    ) -> List[Dict[str, Any]]:
        """Get upstream dependencies for a metric from DBT."""
        # This would parse the metric calculation and find referenced tables
        # Simplified for example
        return [
            {
                "id": metric.source_table_id,
                "node_type": "table",
                "type": "source"
            }
        ]
    
    async def find_circular_dependencies(
        self,
        db: AsyncSession,
        project_id: UUID
    ) -> List[List[str]]:
        """
        Find circular dependencies in project lineage.
        
        Returns list of circular paths found.
        """
        # Implementation would use graph algorithms to detect cycles
        # This is a complex operation best done as a private workflow
        return []