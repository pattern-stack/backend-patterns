"""Base classes for API facades with permission-based field filtering.

NOTE: This is a stub implementation for BE-133. The full implementation
will be provided by BE-131.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Generic, TypeVar

if TYPE_CHECKING:
    from pydantic import BaseModel

TResource = TypeVar("TResource")
TPublic = TypeVar("TPublic", bound="BaseModel")
TOwner = TypeVar("TOwner", bound="BaseModel")
TAdmin = TypeVar("TAdmin", bound="BaseModel")


class SchemaBasedAPIBase(Generic[TResource, TPublic, TOwner, TAdmin]):
    """Base class for API facades with permission-based field filtering.

    Automatically selects the appropriate response schema based on viewer
    permissions (public/owner/admin).

    This is a stub implementation for BE-133 demonstration purposes.
    The full implementation will be provided by BE-131.

    Attributes:
        public_schema: Schema for public viewers
        owner_schema: Schema for resource owners
        admin_schema: Schema for administrators

    Usage:
        class MyAPI(SchemaBasedAPIBase[MyModel, PublicSchema, OwnerSchema, AdminSchema]):
            public_schema = PublicSchema
            owner_schema = OwnerSchema
            admin_schema = AdminSchema

            def _is_owner(self, viewer, resource):
                return resource.user_id == viewer.id

        api = MyAPI()
        data = api.serialize_with_permissions(resource, current_user)
    """

    # Schema configuration - override these in subclasses
    public_schema: type[TPublic]
    owner_schema: type[TOwner]
    admin_schema: type[TAdmin]

    def _is_owner(self, viewer: Any, resource: TResource) -> bool:
        """Check if viewer owns the resource.

        Override this method to implement ownership logic.

        Args:
            viewer: User object (typically with id and is_superuser attributes)
            resource: Resource instance being accessed

        Returns:
            True if viewer owns the resource
        """
        return False

    def _is_admin(self, viewer: Any) -> bool:
        """Check if viewer is an administrator.

        Args:
            viewer: User object

        Returns:
            True if viewer is an admin
        """
        return getattr(viewer, "is_superuser", False)

    def get_response_schema(
        self, viewer: Any, resource: TResource
    ) -> type[TPublic | TOwner | TAdmin]:
        """Determine which schema to use based on viewer permissions.

        Args:
            viewer: User object
            resource: Resource instance

        Returns:
            Schema class appropriate for viewer's permission level
        """
        if self._is_admin(viewer):
            return self.admin_schema
        if self._is_owner(viewer, resource):
            return self.owner_schema
        return self.public_schema

    def serialize_with_permissions(
        self, resource: TResource, viewer: Any
    ) -> dict[str, Any]:
        """Serialize resource using permission-appropriate schema.

        Args:
            resource: Resource instance to serialize
            viewer: User object viewing the resource

        Returns:
            Dict with fields filtered by permission level
        """
        schema_class = self.get_response_schema(viewer, resource)
        schema_instance = schema_class.model_validate(resource)
        return schema_instance.model_dump()

    def serialize_list_with_permissions(
        self, resources: list[TResource], viewer: Any
    ) -> list[dict[str, Any]]:
        """Serialize list of resources with permission filtering.

        Args:
            resources: List of resource instances
            viewer: User object viewing the resources

        Returns:
            List of dicts with fields filtered by permission level
        """
        return [
            self.serialize_with_permissions(resource, viewer) for resource in resources
        ]
