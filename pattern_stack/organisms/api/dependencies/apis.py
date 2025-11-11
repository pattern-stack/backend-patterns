"""Dependency injection helpers for API facades.

NOTE: This is a stub implementation for BE-133. The full implementation
will be provided by BE-132.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, TypeVar

if TYPE_CHECKING:
    from collections.abc import Callable

    from pattern_stack.molecules.apis import SchemaBasedAPIBase

TAPIFacade = TypeVar("TAPIFacade", bound="SchemaBasedAPIBase[Any, Any, Any, Any]")


def create_api_dependency(api_class: type[TAPIFacade]) -> Callable[[], TAPIFacade]:
    """Create a FastAPI dependency that returns an API facade instance.

    This is a stub implementation for BE-133 demonstration purposes.
    The full implementation will be provided by BE-132.

    Args:
        api_class: API facade class to instantiate

    Returns:
        Dependency function that creates API facade instance

    Usage:
        from pattern_stack.organisms.api.dependencies import create_api_dependency
        from fastapi import Depends

        get_transaction_api = create_api_dependency(TransactionAPI)

        @router.get("/transactions/{id}")
        async def get_transaction(
            transaction_api: TransactionAPI = Depends(get_transaction_api)
        ):
            return transaction_api.serialize_with_permissions(transaction, user)
    """

    def dependency() -> TAPIFacade:
        """Dependency function that creates API facade instance."""
        return api_class()

    return dependency
