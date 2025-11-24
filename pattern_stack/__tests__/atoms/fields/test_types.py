"""Tests for field type definitions."""

from pattern_stack.atoms.fields.types import (
    ConflictResolution,
    FieldType,
    FixedFieldSync,
    SourceType,
    SyncDirection,
)


class TestFieldType:
    """Tests for FieldType enum."""

    def test_field_type_values(self) -> None:
        """Test all FieldType values exist."""
        assert FieldType.TEXT == "text"
        assert FieldType.TEXTAREA == "textarea"
        assert FieldType.NUMBER == "number"
        assert FieldType.BOOLEAN == "boolean"
        assert FieldType.DATE == "date"
        assert FieldType.DATETIME == "datetime"
        assert FieldType.EMAIL == "email"
        assert FieldType.URL == "url"
        assert FieldType.PHONE == "phone"
        assert FieldType.CURRENCY == "currency"
        assert FieldType.PERCENTAGE == "percentage"
        assert FieldType.SELECT == "select"
        assert FieldType.MULTISELECT == "multiselect"
        assert FieldType.REFERENCE == "reference"

    def test_field_type_is_string_enum(self) -> None:
        """Test FieldType can be used as string."""
        assert str(FieldType.TEXT) == "FieldType.TEXT"
        assert FieldType.TEXT.value == "text"
        assert FieldType("text") == FieldType.TEXT

    def test_field_type_count(self) -> None:
        """Test all expected field types are present."""
        assert len(FieldType) == 14


class TestSourceType:
    """Tests for SourceType enum."""

    def test_source_type_values(self) -> None:
        """Test all SourceType values exist."""
        assert SourceType.SYSTEM == "system"
        assert SourceType.ORG == "org"
        assert SourceType.USER == "user"
        assert SourceType.EXTERNAL == "external"

    def test_source_type_is_string_enum(self) -> None:
        """Test SourceType can be used as string."""
        assert SourceType.ORG.value == "org"
        assert SourceType("org") == SourceType.ORG

    def test_source_type_count(self) -> None:
        """Test all expected source types are present."""
        assert len(SourceType) == 4


class TestSyncDirection:
    """Tests for SyncDirection enum."""

    def test_sync_direction_values(self) -> None:
        """Test all SyncDirection values exist."""
        assert SyncDirection.INBOUND == "inbound"
        assert SyncDirection.OUTBOUND == "outbound"
        assert SyncDirection.BIDIRECTIONAL == "bidirectional"

    def test_sync_direction_count(self) -> None:
        """Test all expected sync directions are present."""
        assert len(SyncDirection) == 3


class TestConflictResolution:
    """Tests for ConflictResolution enum."""

    def test_conflict_resolution_values(self) -> None:
        """Test all ConflictResolution values exist."""
        assert ConflictResolution.EXTERNAL_WINS == "external_wins"
        assert ConflictResolution.LOCAL_WINS == "local_wins"
        assert ConflictResolution.NEWEST_WINS == "newest_wins"
        assert ConflictResolution.MANUAL == "manual"

    def test_conflict_resolution_count(self) -> None:
        """Test all expected conflict resolutions are present."""
        assert len(ConflictResolution) == 4


class TestFixedFieldSync:
    """Tests for FixedFieldSync enum."""

    def test_fixed_field_sync_values(self) -> None:
        """Test all FixedFieldSync values exist."""
        assert FixedFieldSync.ALWAYS == "always"
        assert FixedFieldSync.ON_CREATE == "on_create"
        assert FixedFieldSync.MANUAL == "manual"
        assert FixedFieldSync.NEVER == "never"

    def test_fixed_field_sync_count(self) -> None:
        """Test all expected fixed field sync options are present."""
        assert len(FixedFieldSync) == 4
