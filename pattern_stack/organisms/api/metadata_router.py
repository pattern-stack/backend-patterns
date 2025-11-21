"""Reusable metadata router factory for dynamic UI generation.

This module provides a factory function for creating standardized metadata
endpoints for any entity without code duplication. The generated router
includes a GET /{entity_name}/columns endpoint that returns column metadata
for dynamic frontend rendering.

Example:
    >>> from pattern_stack.organisms.api.dependencies import create_api_dependency
    >>> from pattern_stack.organisms.api.metadata_router import create_metadata_router
    >>> from my_app.molecules.apis import AccountAPI
    >>>
    >>> # Create API dependency
    >>> get_account_api = create_api_dependency(AccountAPI)
    >>>
    >>> # Create metadata router
    >>> metadata_router = create_metadata_router(
    ...     entity_name="accounts",
    ...     api_dependency=get_account_api,
    ...     tags=["accounts", "metadata"]
    ... )
    >>>
    >>> # Include in parent router
    >>> router.include_router(metadata_router)
"""

from collections.abc import Callable, Coroutine, Sequence
from typing import Any, Literal, cast

from fastapi import APIRouter, Depends, Query

from pattern_stack.atoms.metadata.schemas import ColumnMetadataResponse


def create_metadata_router(
    entity_name: str,
    api_dependency: Callable[[], Coroutine[Any, Any, Any]],
    tags: Sequence[str] | None = None,
) -> APIRouter:
    """Create metadata router for entity.

    Generates an APIRouter with GET /{entity_name}/columns endpoint that
    returns column metadata for dynamic UI generation. The endpoint supports
    different view types (list, detail, form) and includes comprehensive
    OpenAPI documentation.

    Args:
        entity_name: Entity name (e.g., "accounts", "activities", "deals").
            Used to construct the endpoint path.
        api_dependency: FastAPI dependency that provides API facade instance.
            The API facade must implement get_column_metadata(view) method.
        tags: Optional list of OpenAPI tags for the router. Defaults to
            [entity_name] if not provided.

    Returns:
        Configured APIRouter with metadata endpoint ready to be included
        in a parent router or FastAPI app.

    Example:
        >>> # In your router file
        >>> from pattern_stack.organisms.api.dependencies import create_api_dependency
        >>> from pattern_stack.organisms.api.metadata_router import create_metadata_router
        >>> from my_app.molecules.apis import AccountAPI
        >>>
        >>> # Create API dependency
        >>> get_account_api = create_api_dependency(AccountAPI)
        >>>
        >>> # Create metadata router
        >>> metadata_router = create_metadata_router(
        ...     entity_name="accounts",
        ...     api_dependency=get_account_api,
        ...     tags=["accounts", "metadata"]
        ... )
        >>>
        >>> # Include in parent router
        >>> router = APIRouter(prefix="/api")
        >>> router.include_router(metadata_router)

    Notes:
        - The API facade must implement get_column_metadata(view) method
        - View parameter supports: "list", "detail", "form"
        - Responses are permission-filtered based on viewer context
        - Endpoint includes comprehensive OpenAPI documentation with examples
    """
    # Default tags to entity name if not provided
    router_tags: Sequence[str] = [entity_name] if tags is None else tags

    # Create router with tags
    router = APIRouter(tags=list(router_tags))

    # Define the metadata endpoint
    @router.get(
        f"/{entity_name}/columns",
        response_model=ColumnMetadataResponse,
        summary=f"Get {entity_name} column metadata",
        description=f"""Get column metadata for {entity_name} entity.

Returns semantic metadata about fields/columns for dynamic UI generation.
The response is filtered based on viewer permissions.

**View Types**:
- `list`: Columns for table/list views (subset of fields)
- `detail`: Columns for detail/view pages (all visible fields)
- `form`: Columns for create/edit forms (editable fields)

**Use Cases**:
- Generate table columns dynamically
- Build forms without hardcoding fields
- Create detail views that adapt to permissions
- Type-safe frontend with generated TypeScript types

**Permission Filtering**:
- The API facade applies permission filtering based on viewer context
- Different users may receive different sets of columns
- Admin users typically see all columns
- Regular users see limited columns based on business rules
        """,
        responses={
            200: {
                "description": "Column metadata retrieved successfully",
                "content": {
                    "application/json": {
                        "example": {
                            "columns": [
                                {
                                    "field": "name",
                                    "label": "Account Name",
                                    "type": "text",
                                    "importance": "critical",
                                    "sortable": True,
                                    "filterable": True,
                                    "visible": True,
                                    "required": True,
                                    "computed": False,
                                }
                            ],
                            "entity": entity_name,
                            "view": "list",
                            "version": "1.0",
                        }
                    }
                },
            }
        },
    )
    async def get_columns(
        view: Literal["list", "detail", "form"] = Query(
            default="list",
            description="View type to get metadata for (list, detail, or form)",
        ),
        api: Any = Depends(api_dependency),
    ) -> ColumnMetadataResponse:
        """Get column metadata for entity.

        Args:
            view: View type (list, detail, or form). Controls which columns
                are returned based on their relevance to the view context.
            api: API facade instance (injected via FastAPI dependency injection).
                Must implement get_column_metadata(view) method.

        Returns:
            Column metadata response with permission filtering applied.
            The response includes all metadata necessary for dynamic UI
            rendering including field types, labels, importance, and
            visibility settings.
        """
        result = await api.get_column_metadata(view=view)
        return cast("ColumnMetadataResponse", result)

    return router
