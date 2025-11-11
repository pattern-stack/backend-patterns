"""FastAPI dependency injection helpers for API facades.

This module provides utilities for creating type-safe dependency injection
functions for API facade classes in FastAPI route handlers.
"""

from collections.abc import Callable, Coroutine
from typing import Any, TypeVar

TApi = TypeVar("TApi")


def create_api_dependency(
    api_class: type[TApi],
) -> Callable[[], Coroutine[Any, Any, TApi]]:
    """Create FastAPI dependency for API facade.

    Generates a dependency function that can be used with FastAPI's
    Depends() for type-safe API facade injection into route handlers.

    The generated dependency function creates a new instance of the
    API facade class for each request, ensuring proper isolation
    and testability.

    Args:
        api_class: The API facade class to instantiate. Must have
            a no-argument __init__ method.

    Returns:
        An async dependency function suitable for use with FastAPI's
        Depends(). The function returns an instance of api_class.

    Example:
        ```python
        # In dependencies.py
        from my_app.molecules.apis import AccountAPI
        from pattern_stack.organisms.api.dependencies import create_api_dependency

        get_account_api = create_api_dependency(AccountAPI)

        # In router
        from fastapi import APIRouter, Depends

        router = APIRouter()

        @router.get("/accounts")
        async def list_accounts(
            account_api: AccountAPI = Depends(get_account_api),
            current_user: User = Depends(get_current_user),
        ):
            return await account_api.list_for_viewer(current_user)
        ```

    Notes:
        - The API facade class should follow the SchemaBasedAPIBase pattern
          from molecules/apis/base.py for permission-based field filtering
        - Type inference works automatically in route handlers with proper
          IDE support and mypy validation
        - Each request gets a fresh API facade instance
    """

    async def get_api() -> TApi:
        """Async dependency function for API facade injection.

        Returns:
            A new instance of the API facade class.
        """
        return api_class()

    return get_api
