"""Features layer - Data services for specific database models.

Features provide CRUD operations and data-specific business logic for their models.
They import only from the atoms layer and have no knowledge of other features.
"""

__all__ = ["auth"]
