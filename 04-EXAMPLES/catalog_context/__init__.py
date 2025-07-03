"""
Catalog Context - Example Molecular Context Implementation

This context manages data catalog operations including:
- Metrics CRUD and synchronization
- Table schema management
- Lineage calculation
- Full catalog refresh workflows

Demonstrates the dual facade pattern with both API and workflow facades.
"""

from .api_facade import CatalogAPI
from .workflow_facade import CatalogWorkflows

__all__ = ["CatalogAPI", "CatalogWorkflows"]