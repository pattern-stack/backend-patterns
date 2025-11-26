# Fix: Align ui_metadata Schema Between Field() Attributes and FieldDefinition API

## Metadata
- **Issue**: `BE-197`
- **Codebase**: `backend-patterns`
- **Generated**: 2025-11-26
- **Related Issues**: `BE-196` (auto-register field routers)

## Issue Context

### Problem Statement
The `ui_metadata` JSON schema in the FieldDefinition API doesn't match the `ui_*` attributes used in model Field() definitions. This creates confusion and prevents unified metadata handling when combining static and dynamic fields.

**Key Inconsistencies**:

| Model Field() | API ui_metadata | Issue |
|--------------|-----------------|-------|
| `ui_help` | `description` | Different naming |
| `ui_importance="primary"` | `importance="medium"` | Different value scale |
| `ui_visible` | Not in API | Missing attribute |
| No validation | Any JSON accepted | Silent failures |

### Solution Approach

Create an explicit `UIMetadata` Pydantic model for validation with:
1. Keys that match Field() attributes (without `ui_` prefix for brevity)
2. Importance values matching Field() (`primary`/`secondary`/`tertiary`)
3. All Field() ui_* attributes supported
4. Clear validation errors at API boundary

### Success Criteria
- [ ] `UIMetadata` Pydantic model defined with all Field() ui_* attributes
- [ ] Importance values: `primary`, `secondary`, `tertiary` (matching Field)
- [ ] `ui_help` maps to `help` (not `description`) for consistency
- [ ] Schema validation catches invalid keys at API boundary
- [ ] `FieldDefinition.to_column_metadata()` maps values correctly
- [ ] Backward compatible - existing valid payloads still work
- [ ] Tests validate schema alignment

## Codebase Analysis

### Relevant Patterns

**Field() UI Parameters** (`pattern_stack/atoms/patterns/fields.py:105-114`)
```python
def __init__(
    self,
    field_type: type[Any],
    *,
    # ... other params ...
    ui_label: str | None = None,
    ui_type: UIType | None = None,
    ui_importance: UIImportance = "tertiary",
    ui_group: str | None = None,
    ui_sortable: bool | None = None,
    ui_filterable: bool | None = None,
    ui_format: dict[str, Any] | None = None,
    ui_visible: bool = True,
    ui_help: str | None = None,
    ui_placeholder: str | None = None,
):
```

**Field() UIImportance Type** (`pattern_stack/atoms/patterns/fields.py:51-55`)
```python
UIImportance = Literal[
    "primary",    # Primary/required business field
    "secondary",  # Supporting information
    "tertiary",   # Optional/metadata field
]
```

**API UIImportance Enum** (`pattern_stack/atoms/metadata/schemas.py:91-112`)
```python
class UIImportance(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"
```

**FieldDefinitionCreate Schema** (`pattern_stack/atoms/fields/schemas.py:82-86`)
```python
ui_metadata: dict[str, Any] = Field(
    default_factory=dict,
    description="UI hints: label, importance, group, etc.",
)
```
No validation - accepts any JSON.

**to_column_metadata() Mapping** (`pattern_stack/atoms/fields/models.py:256-268`)
```python
# Map importance from string to UIImportance enum
importance_str: str = cast("str", ui_meta.get("importance", "medium"))
importance_mapping = {
    "critical": UIImportance.CRITICAL,
    "high": UIImportance.HIGH,
    "medium": UIImportance.MEDIUM,
    "low": UIImportance.LOW,
    "minimal": UIImportance.MINIMAL,
}
```
Uses severity scale, not semantic scale.

### The Mismatch

**Field() uses semantic importance**:
- `primary` = Most important, always show
- `secondary` = Supporting info
- `tertiary` = Optional/metadata

**API expects severity scale**:
- `critical`/`high`/`medium`/`low`/`minimal`

These are conceptually different and don't map cleanly.

### Similar Implementations

**ColumnMetadata Schema** (`pattern_stack/atoms/metadata/schemas.py:115-170`)
```python
class ColumnMetadata(BaseModel):
    field: str
    label: str
    type: UIType
    importance: UIImportance
    group: str | None = None
    sortable: bool = True
    filterable: bool = True
    format: dict[str, Any] | None = None
    description: str | None = None  # Note: 'description' not 'help'
    placeholder: str | None = None
    visible: bool = True
    required: bool = False
    computed: bool = False
```

This is the target schema that everything should align with.

### Architectural Constraints

1. **Backward Compatibility**: Existing API payloads should continue to work
2. **Type Safety**: Use Pydantic for validation, not runtime checks
3. **Single Source of Truth**: Field() attributes define the canonical names
4. **Introspection Integration**: Must work with `introspect_model()` output

## Implementation Plan

### Phase 1: Define UIMetadataSchema

**Why**: Create validated schema for API ui_metadata field.

**Tasks**:
1. Create `UIMetadataSchema` Pydantic model
   - File: `pattern_stack/atoms/fields/schemas.py`
   - Action: Define model with all Field() ui_* attributes (sans prefix)
   - Pattern: Match ColumnMetadata structure where applicable

2. Define semantic importance type
   - File: `pattern_stack/atoms/fields/schemas.py`
   - Action: Add `SemanticImportance` enum matching Field() values
   - Values: `primary`, `secondary`, `tertiary`

### Phase 2: Update API Schemas

**Why**: Use validated UIMetadataSchema in API schemas.

**Tasks**:
1. Update `FieldDefinitionCreate` to use `UIMetadataSchema`
   - File: `pattern_stack/atoms/fields/schemas.py`
   - Action: Change `ui_metadata: dict[str, Any]` to `ui_metadata: UIMetadataSchema | None`
   - Pattern: Optional with default None

2. Update `FieldDefinitionUpdate` similarly
   - File: `pattern_stack/atoms/fields/schemas.py`
   - Action: Same change for update schema

3. Update `FieldDefinitionResponse`
   - File: `pattern_stack/atoms/fields/schemas.py`
   - Action: Return `UIMetadataSchema` type

### Phase 3: Update Model Conversion

**Why**: Align `to_column_metadata()` with new schema.

**Tasks**:
1. Update importance mapping in `to_column_metadata()`
   - File: `pattern_stack/atoms/fields/models.py`
   - Action: Map semantic to severity importance
   - Mapping: `primary`→`high`, `secondary`→`medium`, `tertiary`→`low`

2. Update `help` → `description` mapping
   - File: `pattern_stack/atoms/fields/models.py`
   - Action: Map `ui_metadata.help` to output `description`

### Phase 4: Testing

**Why**: Ensure schema validation and backward compatibility.

**Tasks**:
1. Add schema validation tests
   - File: `pattern_stack/__tests__/atoms/fields/test_schemas.py`
   - Action: Test UIMetadataSchema validation

2. Add backward compatibility tests
   - File: `pattern_stack/__tests__/atoms/fields/test_schemas.py`
   - Action: Test that valid existing payloads work

3. Add to_column_metadata mapping tests
   - File: `pattern_stack/__tests__/atoms/fields/test_models.py`
   - Action: Test importance and help mappings

## Detailed Task Breakdown

### Task 1: Create UIMetadataSchema

**File**: `pattern_stack/atoms/fields/schemas.py`

**Action**: Add validated Pydantic model

**Implementation Guidance**:
```python
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field as PydanticField


class SemanticImportance(str, Enum):
    """Semantic importance levels matching Field() ui_importance.

    These values align with Field() definition:
    - primary: Most important, always show
    - secondary: Supporting information
    - tertiary: Optional/metadata field (default)
    """

    PRIMARY = "primary"
    SECONDARY = "secondary"
    TERTIARY = "tertiary"


class UIMetadataSchema(BaseModel):
    """Validated schema for ui_metadata field in FieldDefinition API.

    Attributes match Field() ui_* parameters (without ui_ prefix):
    - label: Display label (ui_label)
    - type: Semantic UI type (ui_type)
    - importance: Business importance (ui_importance)
    - group: Field grouping (ui_group)
    - sortable: Whether sortable (ui_sortable)
    - filterable: Whether filterable (ui_filterable)
    - format: Format hints dict (ui_format)
    - visible: Whether visible (ui_visible)
    - help: Help text (ui_help)
    - placeholder: Placeholder text (ui_placeholder)

    Example:
        >>> metadata = UIMetadataSchema(
        ...     label="Sales Region",
        ...     importance="primary",
        ...     group="custom",
        ...     help="Select the region for this account"
        ... )
    """

    label: str | None = PydanticField(
        default=None,
        description="Display label for the field"
    )
    type: str | None = PydanticField(
        default=None,
        description="Semantic UI type (text, select, etc.)"
    )
    importance: SemanticImportance | None = PydanticField(
        default=None,
        description="Business importance: primary, secondary, tertiary"
    )
    group: str | None = PydanticField(
        default=None,
        description="Logical grouping for forms"
    )
    sortable: bool | None = PydanticField(
        default=None,
        description="Whether field can be sorted"
    )
    filterable: bool | None = PydanticField(
        default=None,
        description="Whether field can be filtered"
    )
    format: dict[str, Any] | None = PydanticField(
        default=None,
        description="Format hints (e.g., {currency: 'USD', decimals: 2})"
    )
    visible: bool | None = PydanticField(
        default=None,
        description="Whether visible by default"
    )
    help: str | None = PydanticField(
        default=None,
        description="Help text for forms/tooltips"
    )
    placeholder: str | None = PydanticField(
        default=None,
        description="Placeholder text for inputs"
    )

    model_config = {
        "extra": "forbid",  # Reject unknown keys
    }
```

**Reference**: `pattern_stack/atoms/patterns/fields.py:105-114`

**Tests**: In `test_schemas.py`

### Task 2: Update FieldDefinitionCreate

**File**: `pattern_stack/atoms/fields/schemas.py`

**Action**: Use UIMetadataSchema instead of dict

**Implementation Guidance**:
```python
class FieldDefinitionCreate(BaseModel):
    """Schema for creating a field definition."""

    source_type: SourceType = Field(...)
    source_id: UUID = Field(...)
    entity_type: str = Field(...)
    field_name: str = Field(...)
    field_type: FieldType = Field(...)

    # CHANGED: Use validated schema instead of dict
    ui_metadata: UIMetadataSchema | None = Field(
        default=None,
        description="UI hints: label, importance, group, help, etc."
    )

    # ... rest unchanged ...
```

**Note**: Change default from `dict()` to `None` to distinguish "no metadata" from "empty metadata".

**Reference**: `pattern_stack/atoms/fields/schemas.py:51-126`

### Task 3: Update to_column_metadata() Mapping

**File**: `pattern_stack/atoms/fields/models.py`

**Action**: Map semantic importance to severity, help to description

**Implementation Guidance**:
```python
def to_column_metadata(self) -> dict[str, Any]:
    """Convert to ColumnMetadata-compatible dict."""
    # ... type mapping unchanged ...

    # Extract UI metadata
    ui_meta: dict[str, Any] = cast("dict[str, Any]", self.ui_metadata or {})
    label: str = cast("str", ui_meta.get("label", self.field_name))

    # Map semantic importance to UIImportance severity
    # This preserves backward compatibility with existing code
    # that expects UIImportance enum values
    importance_str: str = cast("str", ui_meta.get("importance", "tertiary"))
    semantic_to_severity = {
        # Semantic (Field() style) -> Severity (UIImportance style)
        "primary": UIImportance.HIGH,
        "secondary": UIImportance.MEDIUM,
        "tertiary": UIImportance.LOW,
        # Also accept severity values for backward compatibility
        "critical": UIImportance.CRITICAL,
        "high": UIImportance.HIGH,
        "medium": UIImportance.MEDIUM,
        "low": UIImportance.LOW,
        "minimal": UIImportance.MINIMAL,
    }
    importance = semantic_to_severity.get(importance_str, UIImportance.MEDIUM)

    # Build ColumnMetadata-compatible dict
    metadata: dict[str, Any] = {
        "field": self.field_name,
        "label": label,
        "type": type_mapping.get(FieldType(self.field_type), UIType.TEXT),
        "importance": importance,
        "required": self.required,
        "visible": self.is_active,
    }

    # Map 'help' to 'description' for ColumnMetadata compatibility
    help_val = ui_meta.get("help")
    if help_val:
        metadata["description"] = help_val

    # ... rest of optional fields ...

    return metadata
```

**Reference**: `pattern_stack/atoms/fields/models.py:221-313`

### Task 4: Add Schema Validation Tests

**File**: `pattern_stack/__tests__/atoms/fields/test_schemas.py`

**Action**: Test UIMetadataSchema validation

**Implementation Guidance**:
```python
import pytest
from pydantic import ValidationError

from pattern_stack.atoms.fields.schemas import (
    UIMetadataSchema,
    SemanticImportance,
    FieldDefinitionCreate,
)
from pattern_stack.atoms.fields.types import SourceType, FieldType


class TestUIMetadataSchema:
    """Test UIMetadataSchema validation."""

    def test_valid_metadata(self):
        """Test valid metadata is accepted."""
        metadata = UIMetadataSchema(
            label="Sales Region",
            importance="primary",
            group="custom",
            help="Select the sales region",
        )
        assert metadata.label == "Sales Region"
        assert metadata.importance == SemanticImportance.PRIMARY

    def test_rejects_invalid_importance(self):
        """Test that invalid importance values are rejected."""
        with pytest.raises(ValidationError):
            UIMetadataSchema(importance="critical")  # Not a semantic value

    def test_rejects_unknown_keys(self):
        """Test that unknown keys are rejected."""
        with pytest.raises(ValidationError):
            UIMetadataSchema(section="custom")  # 'section' not valid, use 'group'

    def test_all_fields_optional(self):
        """Test that all fields are optional."""
        metadata = UIMetadataSchema()
        assert metadata.label is None
        assert metadata.importance is None

    def test_valid_importance_values(self):
        """Test all valid importance values."""
        for importance in ["primary", "secondary", "tertiary"]:
            metadata = UIMetadataSchema(importance=importance)
            assert metadata.importance.value == importance


class TestFieldDefinitionCreateWithUIMetadata:
    """Test FieldDefinitionCreate with UIMetadataSchema."""

    def test_accepts_valid_ui_metadata(self):
        """Test that valid ui_metadata is accepted."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata=UIMetadataSchema(
                label="Region",
                importance="primary",
            ),
        )
        assert data.ui_metadata.label == "Region"

    def test_accepts_none_ui_metadata(self):
        """Test that None ui_metadata is accepted."""
        data = FieldDefinitionCreate(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata=None,
        )
        assert data.ui_metadata is None

    def test_rejects_invalid_ui_metadata_keys(self):
        """Test that invalid keys in ui_metadata are rejected."""
        with pytest.raises(ValidationError):
            FieldDefinitionCreate(
                source_type=SourceType.ORG,
                source_id=uuid4(),
                entity_type="account",
                field_name="region",
                field_type=FieldType.SELECT,
                ui_metadata={"section": "custom"},  # Invalid key
            )
```

**Reference**: Existing tests in `test_schemas.py`

### Task 5: Add Model Conversion Tests

**File**: `pattern_stack/__tests__/atoms/fields/test_models.py`

**Action**: Test to_column_metadata() mappings

**Implementation Guidance**:
```python
class TestToColumnMetadataImportanceMapping:
    """Test importance mapping in to_column_metadata()."""

    def test_semantic_primary_maps_to_high(self):
        """Test that 'primary' maps to UIImportance.HIGH."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"importance": "primary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.HIGH

    def test_semantic_secondary_maps_to_medium(self):
        """Test that 'secondary' maps to UIImportance.MEDIUM."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="notes",
            field_type=FieldType.TEXTAREA,
            ui_metadata={"importance": "secondary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.MEDIUM

    def test_semantic_tertiary_maps_to_low(self):
        """Test that 'tertiary' maps to UIImportance.LOW."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="internal",
            field_type=FieldType.TEXT,
            ui_metadata={"importance": "tertiary"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.LOW

    def test_help_maps_to_description(self):
        """Test that 'help' maps to 'description' in output."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"help": "Select the sales region"},
        )
        metadata = field_def.to_column_metadata()
        assert metadata["description"] == "Select the sales region"

    def test_backward_compatible_severity_values(self):
        """Test that severity values still work for backward compatibility."""
        field_def = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=uuid4(),
            entity_type="account",
            field_name="region",
            field_type=FieldType.SELECT,
            ui_metadata={"importance": "critical"},  # Old severity style
        )
        metadata = field_def.to_column_metadata()
        assert metadata["importance"] == UIImportance.CRITICAL
```

**Reference**: Existing tests in `test_models.py`

## File Changes

### Files to Modify

#### `pattern_stack/atoms/fields/schemas.py`
**Why**: Add validated UIMetadataSchema, update API schemas

**Changes**:
- Add `SemanticImportance` enum
- Add `UIMetadataSchema` Pydantic model
- Update `FieldDefinitionCreate.ui_metadata` type
- Update `FieldDefinitionUpdate.ui_metadata` type
- Update `FieldDefinitionResponse.ui_metadata` type

**Lines affected**: ~50-80

**Complexity**: medium

#### `pattern_stack/atoms/fields/models.py`
**Why**: Update importance and help mapping in to_column_metadata()

**Changes**:
- Update importance mapping to handle semantic values
- Map `help` to `description` in output

**Lines affected**: ~20-30

**Complexity**: low

#### `pattern_stack/__tests__/atoms/fields/test_schemas.py`
**Why**: Add tests for UIMetadataSchema

**Changes**:
- Add `TestUIMetadataSchema` class
- Add `TestFieldDefinitionCreateWithUIMetadata` class

**Lines affected**: ~80-100

**Complexity**: low

#### `pattern_stack/__tests__/atoms/fields/test_models.py`
**Why**: Add tests for mapping changes

**Changes**:
- Add `TestToColumnMetadataImportanceMapping` class

**Lines affected**: ~50-60

**Complexity**: low

### Files to Create

None - all changes are to existing files.

## Testing Strategy

### Unit Tests

**File**: `pattern_stack/__tests__/atoms/fields/test_schemas.py`

**Test Cases**:
1. **test_valid_metadata**
   - Setup: Create UIMetadataSchema with valid values
   - Action: Instantiate model
   - Assert: Values stored correctly

2. **test_rejects_invalid_importance**
   - Setup: Invalid importance value
   - Action: Try to create UIMetadataSchema
   - Assert: ValidationError raised

3. **test_rejects_unknown_keys**
   - Setup: Unknown key like "section"
   - Action: Try to create UIMetadataSchema
   - Assert: ValidationError raised with helpful message

4. **test_all_fields_optional**
   - Setup: Empty UIMetadataSchema
   - Action: Create model with no args
   - Assert: All fields are None

### Integration Tests

Existing router tests in `test_field_router.py` will validate end-to-end behavior.

### Edge Cases

1. **Empty ui_metadata**
   - Scenario: `ui_metadata=None` or `ui_metadata={}`
   - Expected: Defaults used in to_column_metadata()
   - Test: `test_accepts_none_ui_metadata`

2. **Mixed importance values**
   - Scenario: Database has old severity values
   - Expected: Both semantic and severity values accepted
   - Test: `test_backward_compatible_severity_values`

3. **Nested format dict**
   - Scenario: `format={"currency": "USD", "decimals": 2}`
   - Expected: Preserved in output
   - Test: `test_format_dict_preserved`

## Dependencies

### Existing Dependencies Used
- `Pydantic`: Schema validation, BaseModel
- No new dependencies needed

### New Dependencies Needed
None

## Validation Commands

Execute these commands to validate implementation:

```bash
# Run specific test files
uv run pytest pattern_stack/__tests__/atoms/fields/test_schemas.py -v
uv run pytest pattern_stack/__tests__/atoms/fields/test_models.py -v

# Run all field tests
uv run pytest pattern_stack/__tests__/atoms/fields/ -v

# Run router tests (integration)
make services-up
uv run pytest pattern_stack/__tests__/atoms/api/routers/test_field_router.py -v

# Run linting
make lint

# Run type checking
make typecheck

# Run all CI checks
make ci
```

All commands must pass with zero errors.

## Implementation Notes

### Important Gotchas

1. **extra="forbid"**: The UIMetadataSchema uses `extra="forbid"` to reject unknown keys. This provides clear validation errors instead of silent acceptance.

2. **Backward Compatibility**: The `to_column_metadata()` mapping must accept BOTH semantic (`primary`/`secondary`/`tertiary`) AND severity (`critical`/`high`/`medium`/`low`/`minimal`) values. Existing data may use severity values.

3. **None vs Empty Dict**: Changed default from `dict()` to `None`. Code that accesses `ui_metadata` must handle `None` case.

4. **help vs description**: The Field() attribute is `ui_help` but ColumnMetadata uses `description`. The UIMetadataSchema uses `help` to match Field(), but `to_column_metadata()` outputs as `description`.

### Performance Considerations
None - Pydantic validation is fast and happens once at request time.

### Security Considerations
None - schema validation improves security by rejecting unexpected input.

### Future Enhancements

1. **Custom type validation**: Could validate `type` field against UIType enum
2. **Format schema**: Could define structured format schemas for currency, percentage, etc.
3. **Deprecation warnings**: Could warn when severity values used, suggesting semantic values

## References

### Code References
- `pattern_stack/atoms/patterns/fields.py:51-55` - UIImportance type in Field
- `pattern_stack/atoms/patterns/fields.py:105-114` - Field() ui_* parameters
- `pattern_stack/atoms/metadata/schemas.py:91-112` - UIImportance enum
- `pattern_stack/atoms/metadata/schemas.py:115-170` - ColumnMetadata schema
- `pattern_stack/atoms/fields/schemas.py:51-126` - FieldDefinitionCreate
- `pattern_stack/atoms/fields/models.py:221-313` - to_column_metadata()

### Documentation
- `docs/EXTENSIBLE_FIELDS.md` - Field system overview

## Estimated Effort
Small - 1 day

## Ready for Implementation
This spec is complete and ready for `/implement` workflow.
