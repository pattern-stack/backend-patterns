"""Example: Integrating field definition endpoints.

This shows how to add custom field management to an entity's API.
In a real application, you would include this router in your app.py.

Example usage in app.py:
    from examples.finance_tracker.organisms.api.routers.fields_example import (
        accounts_fields_router,
    )

    app.include_router(accounts_fields_router)

This provides endpoints:
- GET /api/accounts/fields/ - List field definitions
- POST /api/accounts/fields/ - Create field definition
- GET /api/accounts/fields/{field_id} - Get field definition
- PATCH /api/accounts/fields/{field_id} - Update field definition
- DELETE /api/accounts/fields/{field_id} - Deactivate field definition
- GET /api/accounts/fields/metadata - Get extended column metadata
"""

from pattern_stack.atoms.api.routers.fields import create_field_router

# Create field router for accounts
# This adds custom field management endpoints for the Account entity
accounts_fields_router = create_field_router(
    entity_type="account",
    prefix="/api/accounts/fields",
    tags=["Account Fields"],
)

# Note: The model_class parameter is not passed to create_field_router
# because the router factory doesn't accept it. Instead, model introspection
# happens at request time if needed, or can be added through router customization.
#
# To use this in your app:
#
# 1. Import in app.py:
#    from examples.finance_tracker.organisms.api.routers.fields_example import (
#        accounts_fields_router,
#    )
#
# 2. Include router:
#    app.include_router(accounts_fields_router)
#
# 3. Access endpoints:
#    - POST /api/accounts/fields/ - Create custom field
#    - GET /api/accounts/fields/ - List all custom fields
#    - GET /api/accounts/fields/{field_id} - Get specific field
#    - PATCH /api/accounts/fields/{field_id} - Update field
#    - DELETE /api/accounts/fields/{field_id} - Deactivate field
#    - GET /api/accounts/fields/metadata - Get all fields (system + custom)


__all__ = ["accounts_fields_router"]
