"""Base class for metadata-aware API facades.

This module provides MetadataAPIBase, which enables automatic generation
of column metadata from Pattern Stack models with permission filtering
and customizable sorting.

Example:
    >>> from pattern_stack.molecules.apis import MetadataAPIBase
    >>> from myapp.features.accounts.models import Account
    >>>
    >>> class AccountAPI(MetadataAPIBase):
    ...     def __init__(self, user):
    ...         self.user = user
    ...
    ...     async def get_account_metadata(self, view: str = "list"):
    ...         return await self.get_column_metadata(
    ...             model_class=Account,
    ...             feature_name="accounts",
    ...             entity_name="account",
    ...             view=view
    ...         )
    ...
    ...     def _filter_by_permissions(self, columns):
    ...         # Custom permission logic
    ...         if not self.user.is_manager:
    ...             return [c for c in columns if c['field'] != 'salary']
    ...         return columns
"""

from typing import Any

from pattern_stack.atoms.metadata.introspection import (
    introspect_model,
    load_ui_config,
)
from pattern_stack.atoms.metadata.schemas import (
    ColumnMetadata,
    ColumnMetadataResponse,
)
from pattern_stack.atoms.patterns.base import BasePattern


class MetadataAPIBase:
    """Base class for generating column metadata with permissions.

    Provides a reusable foundation for entity-specific API facades to
    generate metadata about their models. Includes hooks for custom
    permission filtering and column sorting.

    Subclasses should:
    - Store user context (self.user) for permission checks
    - Override _filter_by_permissions() for custom permission logic
    - Override _sort_columns() for custom sorting logic

    Attributes:
        user: Optional user context for permission filtering

    Example:
        >>> # 3-level API with custom permission logic
        >>> class DealAPI(MetadataAPIBase):
        ...     def __init__(self, user):
        ...         self.user = user
        ...
        ...     def _filter_by_permissions(self, columns):
        ...         # Admin sees everything
        ...         if self.user.is_superuser:
        ...             return columns
        ...
        ...         # Regular users: hide financial fields
        ...         hidden_fields = {'actual_value', 'acv', 'commission'}
        ...         return [c for c in columns if c['field'] not in hidden_fields]
        ...
        ...     async def get_deal_metadata(self, view="list"):
        ...         return await self.get_column_metadata(
        ...             model_class=Deal,
        ...             feature_name="deals",
        ...             entity_name="deal",
        ...             view=view
        ...         )
    """

    async def get_column_metadata(
        self,
        model_class: type[BasePattern],
        feature_name: str,
        entity_name: str,
        view: str = "list",
    ) -> ColumnMetadataResponse:
        """Get column metadata with permissions applied.

        This method orchestrates the metadata generation pipeline:
        1. Load ui_config overrides for the feature
        2. Introspect model to extract field metadata
        3. Apply permission filtering (via _filter_by_permissions hook)
        4. Sort columns (via _sort_columns hook)
        5. Return structured response

        Args:
            model_class: The model class to introspect (must inherit from BasePattern)
            feature_name: Feature name for loading ui_config (e.g., "accounts")
            entity_name: Entity name for response metadata (e.g., "account")
            view: View type for view-specific configs ("list", "detail", "form")

        Returns:
            ColumnMetadataResponse with filtered and sorted column metadata

        Example:
            >>> api = AccountAPI(user=current_user)
            >>> response = await api.get_column_metadata(
            ...     model_class=Account,
            ...     feature_name="accounts",
            ...     entity_name="account",
            ...     view="list"
            ... )
            >>> response.entity
            'account'
            >>> len(response.columns)
            12  # Number of visible columns after filtering

        Note:
            The introspection utility handles merging Field.ui_* attributes
            with ui_config overrides. This method focuses on permission
            filtering and sorting.
        """
        # 1. Load config overrides from ui_config.py
        config = load_ui_config(feature_name, view)

        # 2. Introspect model to get column metadata
        columns = introspect_model(model_class, config, view)

        # 3. Apply permission filtering (extensible hook)
        columns = self._filter_by_permissions(columns)

        # 4. Sort columns (extensible hook)
        columns = self._sort_columns(columns)

        # 5. Normalize values to match schema enums
        # The introspection utility returns raw types/importance levels that need
        # to be normalized to match the UIType and UIImportance enums

        # Map importance levels: introspection → schema
        importance_mapping = {
            "primary": "high",
            "secondary": "medium",
            "tertiary": "low",
        }

        # Map type values: introspection → UIType
        # Some types from introspection don't have direct UIType equivalents
        type_mapping = {
            "uuid": "text",  # UUIDs display as text
            "money": "currency",  # Map to currency type
            "longtext": "textarea",  # Long text displays as textarea
            "enum": "select",  # Enums display as select dropdowns
        }

        for col in columns:
            # Normalize importance
            if "importance" in col and col["importance"] in importance_mapping:
                col["importance"] = importance_mapping[col["importance"]]

            # Normalize type
            if "type" in col and col["type"] in type_mapping:
                col["type"] = type_mapping[col["type"]]

        # 6. Create and return response
        return ColumnMetadataResponse(
            columns=[ColumnMetadata(**c) for c in columns],
            entity=entity_name,
            view=view,
            version="1.0",
        )

    def _filter_by_permissions(
        self, columns: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Filter columns based on user permissions.

        Override this method in subclasses for custom permission logic.

        Default implementation provides basic admin/regular user filtering.
        If you need entity-specific permission logic, override this method.

        Default behavior:
        - No user context: Return all columns (permissive default)
        - Admin user (is_superuser=True): Return all columns
        - Regular user: Hide admin-only fields (created_by, updated_by, deleted_at)

        Args:
            columns: List of column metadata dicts from introspection

        Returns:
            Filtered list of column metadata dicts

        Example:
            Override for custom permission logic:

            >>> class AccountAPI(MetadataAPIBase):
            ...     def _filter_by_permissions(self, columns):
            ...         # Admin sees everything
            ...         if self.user.is_superuser:
            ...             return columns
            ...
            ...         # Manager sees most fields
            ...         if self.user.is_manager:
            ...             admin_only = ['created_by', 'updated_by']
            ...             return [c for c in columns if c['field'] not in admin_only]
            ...
            ...         # Regular user sees limited fields
            ...         public_fields = ['id', 'name', 'status', 'created_at']
            ...         return [c for c in columns if c['field'] in public_fields]

        Note:
            This method is called after introspection but before sorting.
            Columns at this stage are still dict representations, not
            ColumnMetadata instances.
        """
        # If no user context, return all columns (permissive default)
        # This supports public APIs and makes testing easier
        if not hasattr(self, "user") or self.user is None:
            return columns

        # Admin sees everything
        if getattr(self.user, "is_superuser", False):
            return columns

        # Regular users: hide admin-only audit fields
        # These are sensitive fields that should only be visible to admins
        admin_fields = {"created_by", "updated_by", "deleted_at"}
        return [c for c in columns if c["field"] not in admin_fields]

    def _sort_columns(self, columns: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Sort columns by group, importance, then name.

        Override this method in subclasses for custom sorting logic.

        Default implementation provides semantic business ordering based on
        group and importance metadata.

        Default sorting rules:
        1. Primary: Group order (Basic Info → Financial → Timeline → Details → ungrouped)
        2. Secondary: Importance (primary → secondary → tertiary)
        3. Tertiary: Field name (alphabetical)

        Args:
            columns: List of column metadata dicts after permission filtering

        Returns:
            Sorted list of column metadata dicts

        Example:
            Override for custom sorting:

            >>> class AccountAPI(MetadataAPIBase):
            ...     def _sort_columns(self, columns):
            ...         # Custom group order
            ...         group_order = {
            ...             "Identification": 1,
            ...             "Financial": 2,
            ...             "Relationships": 3,
            ...             None: 999
            ...         }
            ...
            ...         return sorted(columns, key=lambda c: (
            ...             group_order.get(c.get('group'), 999),
            ...             c['field']  # Simple alphabetical within group
            ...         ))

        Note:
            This method is called after permission filtering, so it only
            sorts columns that the user is allowed to see. The frontend
            will receive columns in this order.
        """
        # Define standard group ordering
        # Groups appear in this order, with ungrouped fields last
        group_order = {
            "Basic Info": 1,
            "Financial": 2,
            "Timeline": 3,
            "Details": 4,
            None: 999,  # Ungrouped fields last
        }

        # Define importance ordering (based on spec: critical > high > medium > low > minimal)
        # Note: introspection uses "primary/secondary/tertiary", so we map both
        importance_order = {
            "critical": 0,
            "high": 1,
            "primary": 1,  # Alias for high
            "medium": 2,
            "secondary": 2,  # Alias for medium
            "low": 3,
            "tertiary": 3,  # Alias for low
            "minimal": 4,
        }

        # Sort by: group → importance → field name
        return sorted(
            columns,
            key=lambda c: (
                group_order.get(c.get("group"), 999),
                importance_order.get(c.get("importance", "secondary"), 2),
                c["field"],
            ),
        )
