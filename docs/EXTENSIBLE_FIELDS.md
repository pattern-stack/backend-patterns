# Extensible Fields System

A framework-level capability for adding dynamic custom fields to any Pattern Stack model. Store organization-wide, user-specific, and integration-synced fields in JSONB columns without schema migrations.

## Overview

The Extensible Fields System enables runtime schema extension for Pattern Stack applications. Add custom fields to your entities on-the-fly without database migrations. Perfect for CRM-style applications where different organizations need different fields, or where you're integrating with external systems like Salesforce or HubSpot.

**Key Features:**
- **Zero Schema Migrations** - Add fields without altering database schema
- **Multi-Source Fields** - Support organization, user, and external integration fields
- **Type-Safe Validation** - 14 field types with comprehensive validation
- **External Sync** - Bidirectional sync with CRM systems
- **API-Ready** - Built-in FastAPI router factory for field management
- **UI Integration** - Field metadata aggregation for dynamic forms

## Quick Start

### 1. Add Mixin to Your Model

Add `ExtensibleFieldsMixin` to any Pattern Stack model:

```python
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
from pattern_stack.atoms.patterns.fields import Field

class Account(BasePattern, ExtensibleFieldsMixin):
    __tablename__ = "accounts"

    # Regular schema fields
    name = Field(str, required=True, max_length=100)
    industry = Field(str, max_length=50)

    # ExtensibleFieldsMixin adds:
    # - org_fields: JSONB column for org-defined fields
    # - user_fields: JSONB column for user-specific fields
    # - external_fields: JSONB column for integration fields
```

### 2. Use Custom Fields

Work with custom fields through the mixin's helper methods:

```python
# Create with custom fields
account = Account(
    name="Acme Corp",
    org_fields={"region": "West", "segment": "Enterprise"},
    user_fields={"my_notes": "Call back Tuesday"},
)
await db_session.commit()

# Read custom fields
region = account.get_field_value("region", source="org")  # "West"
notes = account.get_field_value("my_notes", source="user")  # "Call back Tuesday"

# Update custom fields
account.set_field_value("region", "East", source="org")
account.set_field_value("priority", "High", source="org")

# Get all custom fields grouped by source
all_fields = account.get_all_custom_fields()
# Returns:
# {
#     "org": {"region": "East", "priority": "High"},
#     "user": {"my_notes": "Call back Tuesday"},
#     "external": {}
# }
```

### 3. Add API Endpoints (Optional)

Enable field definition management via REST API:

```python
from fastapi import FastAPI
from pattern_stack.atoms.api.routers.fields import create_field_router

app = FastAPI()

# Create field management router
fields_router = create_field_router(
    entity_type="account",
    prefix="/api/accounts/fields",
    tags=["Account Fields"],
)

app.include_router(fields_router)
```

**Custom Database Dependency:**

For applications using testcontainers, multi-tenant setups, or custom database
configuration, you can inject your own database dependency:

```python
from my_app.database import get_db as my_get_db

# Use custom database dependency instead of Pattern Stack's default
fields_router = create_field_router(
    entity_type="account",
    prefix="/api/accounts/fields",
    db_dependency=my_get_db,  # Your custom get_db function
)
```

This is particularly useful when:
- Using testcontainers with dynamic database URLs
- Building multi-tenant applications with per-tenant databases
- Using custom session management or connection pooling

This provides endpoints for CRUD operations on field definitions:
- `POST /api/accounts/fields/` - Create field definition
- `GET /api/accounts/fields/` - List field definitions
- `GET /api/accounts/fields/{field_id}` - Get field definition
- `PATCH /api/accounts/fields/{field_id}` - Update field definition
- `DELETE /api/accounts/fields/{field_id}` - Deactivate field definition
- `GET /api/accounts/fields/metadata` - Get all fields (system + custom)

## Core Concepts

### Field Sources

The system supports four types of field sources:

| Source | Description | Storage | Use Case |
|--------|-------------|---------|----------|
| **system** | Built-in model fields | Database schema | Core entity attributes (name, email, etc.) |
| **org** | Organization-defined fields | `org_fields` JSONB | Org-wide custom fields (region, segment) |
| **user** | User's personal fields | `user_fields` JSONB | Personal notes, tags, reminders |
| **external** | Integration fields | `external_fields` JSONB | Salesforce, HubSpot, etc. |

**Source Format:**
- Organization: `source="org"`
- User: `source="user"`
- External: `source="external:salesforce"` (format: `external:{integration_type}`)

### Field Types

The system provides 14 validated field types:

| Type | Validation | Example Use |
|------|------------|-------------|
| `TEXT` | Max 255 chars | Short text inputs |
| `TEXTAREA` | Multi-line text | Long descriptions |
| `NUMBER` | Numeric values | Quantities, counts |
| `BOOLEAN` | True/false | Yes/no flags |
| `DATE` | Date only (YYYY-MM-DD) | Birth dates, deadlines |
| `DATETIME` | Date + time (ISO 8601) | Timestamps, appointments |
| `EMAIL` | Email validation | Contact emails |
| `URL` | URL validation | Website links |
| `PHONE` | Phone validation | Contact numbers |
| `CURRENCY` | 2 decimal places | Prices, amounts |
| `PERCENTAGE` | 0-100 range | Completion, scores |
| `SELECT` | Single choice from list | Status, priority |
| `MULTISELECT` | Multiple choices | Tags, categories |
| `REFERENCE` | UUID foreign key | Related entity links |

## Components

### ExtensibleFieldsMixin

The mixin adds three JSONB columns to your model:

```python
class ExtensibleFieldsMixin:
    """Adds custom field storage to any model."""

    # JSONB columns
    org_fields: dict[str, Any]      # Organization fields
    user_fields: dict[str, Any]     # User fields
    external_fields: dict[str, dict[str, Any]]  # External: {type: {field: value}}

    # Helper methods
    def get_field_value(self, field_name: str, source: str = "org") -> Any | None:
        """Get custom field value by name and source."""

    def set_field_value(self, field_name: str, value: Any, source: str = "org") -> None:
        """Set custom field value."""

    def get_all_custom_fields(self) -> dict[str, dict[str, Any]]:
        """Get all custom fields grouped by source."""
```

**Storage Structure:**
```python
# org_fields and user_fields: flat dictionaries
org_fields = {"region": "West", "segment": "Enterprise"}

# external_fields: nested by integration type
external_fields = {
    "salesforce": {"SF_Score__c": 85, "SF_Industry": "Technology"},
    "hubspot": {"HS_LifecycleStage": "customer"}
}
```

### FieldDefinition Model

Stores metadata about custom field definitions:

```python
from pattern_stack.atoms.fields.models import FieldDefinition

# Create a field definition
field_def = FieldDefinition(
    source_type="org",
    source_id=org_id,
    entity_type="account",
    field_name="region",
    field_type="select",
    ui_metadata={"label": "Sales Region", "importance": "high"},
    required=True,
    choices=["West", "East", "Central", "International"],
    display_order=10,
)
```

**Key Fields:**
- `source_type` - Source type (org, user, external)
- `source_id` - UUID of owning org/user
- `entity_type` - Target entity (e.g., "account")
- `field_name` - Field name (snake_case)
- `field_type` - Data type (see Field Types)
- `ui_metadata` - UI hints (label, importance, group)
- `validation_rules` - Additional validation (min, max, pattern)
- `choices` - Valid options for SELECT/MULTISELECT
- `display_order` - Sort order for UI rendering

### FieldRegistry Service

Aggregates system fields (from model introspection) with custom field definitions:

```python
from pattern_stack.atoms.fields.registry import FieldRegistry

registry = FieldRegistry(db_session)

# Get all fields for an entity (system + custom)
metadata = await registry.get_effective_fields(
    model_class=Account,
    source_id=org_id,
    user_id=current_user_id,
    integration_types=["salesforce", "hubspot"],
    view="list",
)

# Returns:
# {
#     "columns": [...],           # Flat list of all fields
#     "entity": "account",
#     "view": "list",
#     "version": "1.0",
#     "by_source": {
#         "system": [...],        # From Account model
#         "org": [...],           # Org custom fields
#         "user": [...],          # User custom fields
#         "external": {
#             "salesforce": [...],
#             "hubspot": [...]
#         }
#     }
# }
```

**Use Cases:**
- Dynamic form generation in frontends
- Field validation before saving
- UI rendering with field grouping by source

### ExternalSyncService

Handles bidirectional sync with external integrations:

```python
from pattern_stack.atoms.fields.sync import ExternalSyncService

sync_service = ExternalSyncService(db_session)

# Inbound sync: External -> Local
result = await sync_service.sync_inbound(
    entity=account,
    integration_type="salesforce",
    external_data={
        "Name": "Acme Corp",
        "Industry": "Technology",
        "Custom_Score__c": 85,
    },
)

print(result.fields_updated)  # ["name", "industry", "custom_score"]
print(result.success)          # True

# Outbound sync: Local -> External
data = await sync_service.sync_outbound(
    entity=account,
    integration_type="salesforce",
)
# Returns: {"Custom_Score__c": 85, "Industry": "Technology"}
```

**Features:**
- Conflict resolution strategies (external wins, local wins, newest wins, manual)
- Fixed field mapping (sync to schema fields)
- Value transformation (mapping, formatting)
- Validation with error collection

## Advanced Usage

### External Integration Sync

Configure external field mappings and sync with CRM systems:

```python
from pattern_stack.atoms.fields.models import ExternalFieldMapping
from pattern_stack.atoms.fields.types import (
    FixedFieldSync,
    ConflictResolution,
    SyncDirection,
)

# Create field mapping
mapping = ExternalFieldMapping(
    integration_id=salesforce_integration_id,
    integration_type="salesforce",
    entity_type="account",
    external_field="Industry",
    also_maps_to_fixed="industry",  # Also update schema field
    fixed_field_sync=FixedFieldSync.ON_CREATE,
    conflict_resolution=ConflictResolution.EXTERNAL_WINS,
)
db_session.add(mapping)

# Create field definition
field_def = FieldDefinition(
    source_type="external",
    source_id=org_id,
    entity_type="account",
    field_name="industry",
    field_type="select",
    external_field_id="Industry",
    integration_type="salesforce",
    sync_direction=SyncDirection.BIDIRECTIONAL,
    choices=["Technology", "Finance", "Healthcare", "Retail"],
)
db_session.add(field_def)
await db_session.commit()

# Sync data
result = await sync_service.sync_inbound(
    entity=account,
    integration_type="salesforce",
    external_data={"Industry": "Technology"},
)
# Updates both account.external_fields and account.industry (schema field)
```

### Field Validation

Validate custom field values before saving:

```python
from pattern_stack.atoms.fields.registry import FieldRegistry

registry = FieldRegistry(db_session)

# Validate org field values
values = {"region": "West", "score": "85", "priority": "Critical"}

validated = await registry.validate_field_values(
    entity_type="account",
    source_id=org_id,
    values=values,
    source_type="org",
)

# validated = {"region": "West", "score": 85, "priority": "Critical"}
# Note: score coerced from string to number

# Update account with validated values
account.org_fields.update(validated)
await db_session.commit()
```

### Metadata Aggregation for Dynamic UIs

Fetch complete field metadata for building dynamic forms:

```python
# In your FastAPI endpoint
@router.get("/accounts/form-metadata")
async def get_account_form_metadata(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    registry = FieldRegistry(db)

    metadata = await registry.get_effective_fields(
        model_class=Account,
        source_id=org_id,
        user_id=current_user.id,
        integration_types=["salesforce"],
        view="detail",
    )

    return metadata

# Frontend receives:
# {
#     "columns": [
#         {"key": "name", "type": "text", "required": true, "source": "system"},
#         {"key": "region", "type": "select", "choices": ["West", "East"], "source": "org"},
#         {"key": "my_notes", "type": "textarea", "source": "user"},
#     ],
#     "by_source": {...}  # Grouped for UI sections
# }
```

## Architecture

The Extensible Fields System is organized into layers:

```
atoms/fields/                    # Framework-level atoms
├── types.py                     # Enums (FieldType, SourceType, etc.)
├── validators.py                # Field validation logic
├── models.py                    # FieldDefinition, ExternalFieldMapping
├── mixins.py                    # ExtensibleFieldsMixin
├── schemas.py                   # Pydantic API schemas
├── registry.py                  # FieldRegistry service
├── sync.py                      # ExternalSyncService
└── __init__.py

atoms/api/routers/
└── fields.py                    # Router factory (create_field_router)

atoms/metadata/
└── introspection.py             # System field introspection
```

**Integration Points:**
- **Mixin** - Applied to your feature models
- **Registry** - Used in API endpoints for metadata
- **Sync Service** - Used in integration workflows
- **Router Factory** - Included in organism layer APIs

## Migration Guide

### Adding to Existing Applications

1. **Add Mixin to Model:**
```python
# Before
class Account(BasePattern):
    __tablename__ = "accounts"
    name = Field(str, required=True)

# After
class Account(BasePattern, ExtensibleFieldsMixin):
    __tablename__ = "accounts"
    name = Field(str, required=True)
```

2. **Create Migration:**
```bash
# Generate migration for new JSONB columns
alembic revision --autogenerate -m "Add extensible fields to accounts"
alembic upgrade head
```

3. **Add API Endpoints (Optional):**
```python
# In your organisms/api/routers/accounts.py
from pattern_stack.atoms.api.routers.fields import create_field_router

fields_router = create_field_router("account", prefix="/api/accounts/fields")

# In app.py
app.include_router(fields_router)
```

4. **Start Using:**
```python
# Create field definitions via API
POST /api/accounts/fields/
{
    "source_type": "org",
    "source_id": "<org-uuid>",
    "entity_type": "account",
    "field_name": "region",
    "field_type": "select",
    "choices": ["West", "East", "Central"],
    "ui_metadata": {"label": "Sales Region"}
}

# Use in your code
account.set_field_value("region", "West", source="org")
```

### Example: Finance Tracker

See `examples/finance_tracker/organisms/api/routers/fields_example.py` for a complete integration example.

## Best Practices

1. **Field Naming** - Use snake_case for field names (enforced by validation)
2. **Avoid Reserved Names** - Don't use: id, created_at, updated_at, deleted_at, reference_number
3. **Use Display Order** - Set `display_order` for consistent UI field ordering
4. **Leverage UI Metadata** - Store UI hints like label, importance, group for frontend rendering
5. **Validate Early** - Use FieldRegistry.validate_field_values() before saving
6. **External Sync** - Use sync_direction to control data flow with integrations
7. **Soft Delete** - Deactivate fields with `is_active=False` rather than deleting
8. **Source Isolation** - Keep org, user, and external fields conceptually separate

## Data Lifecycle

### Soft Delete Behavior

When a FieldDefinition is deactivated (`is_active=False`):

1. **Field definition is hidden** - The field will not appear in metadata queries
   returned by `FieldRegistry.get_effective_fields()`
2. **Existing values are preserved** - Field values already stored in entity
   JSONB columns (`org_fields`, `user_fields`, `external_fields`) are NOT
   automatically removed
3. **Historical data retained** - This design preserves data for:
   - Audit trails and compliance
   - Potential field reactivation
   - Data export/migration

### Reactivating a Field

To reactivate a deactivated field:

```python
field_def.is_active = True
await session.commit()
# Field will now appear in metadata queries again
# Existing values are immediately accessible
```

### Data Cleanup (Manual)

If you need to remove orphaned field values after permanently retiring a field,
use direct SQL updates:

```sql
-- Remove specific field from org_fields across all entities
UPDATE accounts
SET org_fields = org_fields - 'deprecated_field_name'
WHERE org_fields ? 'deprecated_field_name';

-- Remove field from user_fields
UPDATE accounts
SET user_fields = user_fields - 'deprecated_field_name'
WHERE user_fields ? 'deprecated_field_name';

-- Remove field from specific integration's external_fields
UPDATE accounts
SET external_fields = jsonb_set(
    external_fields,
    '{salesforce}',
    (external_fields->'salesforce') - 'deprecated_field_name'
)
WHERE external_fields->'salesforce' ? 'deprecated_field_name';
```

**Warning:** Always backup data before running cleanup queries. Consider
creating a migration script for production deployments.

### Best Practices

1. **Deactivate, don't delete** - Always set `is_active=False` rather than
   deleting FieldDefinition records
2. **Document field retirements** - Add comments to the FieldDefinition
   explaining why it was deactivated
3. **Plan data cleanup** - Schedule data cleanup during maintenance windows
4. **Consider field versioning** - For fields that change types, consider
   creating a new field rather than modifying the existing one

## Future Enhancements

Planned improvements for the Extensible Fields System:

- **Computed Fields** - Fields derived from other field values
- **Field Dependencies** - Show/hide fields based on other field values
- **Bulk Operations** - Import/export field definitions
- **Field Templates** - Pre-configured field sets for common use cases
- **Audit Trail** - Track changes to field definitions and values
- **Access Control** - Field-level permissions (read/write by role)
- **Webhooks** - Trigger events when field values change
