"""Test MetadataAPIBase for metadata generation with permissions."""

from uuid import uuid4

import pytest

from pattern_stack.atoms.metadata.schemas import (
    ColumnMetadata,
    ColumnMetadataResponse,
)
from pattern_stack.atoms.patterns import BasePattern, Field
from pattern_stack.molecules.apis.metadata_api_base import MetadataAPIBase


# Mock user class for permission testing
class MockUser:
    """Mock user for testing permission filtering."""

    def __init__(self, is_superuser: bool = False, is_manager: bool = False):
        self.id = uuid4()
        self.is_superuser = is_superuser
        self.is_manager = is_manager


# Mock model for testing
class MockAccount(BasePattern):
    """Mock account model for testing introspection."""

    __tablename__ = "test_accounts_metadata"

    name = Field(str, required=True, max_length=255, index=True)
    value = Field(float, nullable=True)
    created_by = Field(str, nullable=True)  # Admin-only field


# Module-level fixtures
@pytest.fixture
def admin_user():
    """Admin user fixture."""
    return MockUser(is_superuser=True)


@pytest.fixture
def regular_user():
    """Regular user fixture."""
    return MockUser(is_superuser=False)


@pytest.fixture
def manager_user():
    """Manager user fixture."""
    return MockUser(is_superuser=False, is_manager=True)


@pytest.fixture
def mock_api():
    """Create a basic MetadataAPIBase instance for testing."""
    return MetadataAPIBase()


@pytest.fixture
def mock_columns():
    """Create mock column metadata for testing."""
    return [
        {
            "field": "id",
            "label": "ID",
            "type": "uuid",
            "importance": "tertiary",
            "group": None,
            "sortable": True,
            "filterable": True,
        },
        {
            "field": "name",
            "label": "Name",
            "type": "text",
            "importance": "primary",
            "group": "Basic Info",
            "sortable": True,
            "filterable": True,
        },
        {
            "field": "value",
            "label": "Value",
            "type": "number",
            "importance": "secondary",
            "group": "Financial",
            "sortable": True,
            "filterable": True,
        },
        {
            "field": "created_by",
            "label": "Created By",
            "type": "text",
            "importance": "tertiary",
            "group": "Timeline",
            "sortable": False,
            "filterable": False,
        },
        {
            "field": "updated_by",
            "label": "Updated By",
            "type": "text",
            "importance": "tertiary",
            "group": "Timeline",
            "sortable": False,
            "filterable": False,
        },
    ]


@pytest.mark.unit
class TestMetadataAPIBase:
    """Test core MetadataAPIBase functionality."""

    def test_can_instantiate(self, mock_api):
        """MetadataAPIBase can be instantiated."""
        assert isinstance(mock_api, MetadataAPIBase)

    async def test_get_column_metadata_returns_response(self, mock_api):
        """get_column_metadata returns ColumnMetadataResponse."""
        response = await mock_api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Verify response type
        assert isinstance(response, ColumnMetadataResponse)
        assert response.entity == "account"
        assert response.view == "list"
        assert response.version == "1.0"

        # Verify columns are present
        assert len(response.columns) > 0
        assert all(isinstance(col, ColumnMetadata) for col in response.columns)

    async def test_get_column_metadata_integrates_with_introspection(self, mock_api):
        """get_column_metadata calls introspection utility correctly."""
        response = await mock_api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Verify we got metadata from the model's fields
        field_names = {col.field for col in response.columns}

        # Check for fields we know exist in MockAccount
        assert "id" in field_names  # From BasePattern
        assert "name" in field_names  # From MockAccount
        assert "value" in field_names  # From MockAccount
        assert "created_by" in field_names  # From MockAccount

    async def test_get_column_metadata_with_different_views(self, mock_api):
        """get_column_metadata works with different view types."""
        for view in ["list", "detail", "form"]:
            response = await mock_api.get_column_metadata(
                model_class=MockAccount,
                feature_name="accounts",
                entity_name="account",
                view=view,
            )
            assert response.view == view
            assert isinstance(response, ColumnMetadataResponse)


@pytest.mark.unit
class TestPermissionFiltering:
    """Test permission-based field filtering."""

    def test_admin_sees_all_fields(self, admin_user, mock_columns):
        """Admin user sees all fields including admin-only."""
        # Create API with admin user
        api = MetadataAPIBase()
        api.user = admin_user

        # Filter columns
        filtered = api._filter_by_permissions(mock_columns)

        # Admin should see all fields
        assert len(filtered) == len(mock_columns)

        # Verify admin-only fields are present
        field_names = {col["field"] for col in filtered}
        assert "created_by" in field_names
        assert "updated_by" in field_names

    def test_regular_user_hidden_admin_fields(self, regular_user, mock_columns):
        """Regular user has admin-only fields hidden."""
        # Create API with regular user
        api = MetadataAPIBase()
        api.user = regular_user

        # Filter columns
        filtered = api._filter_by_permissions(mock_columns)

        # Regular user should have admin fields hidden
        field_names = {col["field"] for col in filtered}
        assert "created_by" not in field_names
        assert "updated_by" not in field_names

        # But should see other fields
        assert "id" in field_names
        assert "name" in field_names
        assert "value" in field_names

    def test_no_user_shows_all_fields(self, mock_columns):
        """No user context shows all fields (permissive default)."""
        # Create API without user context
        api = MetadataAPIBase()

        # Filter columns (no user set)
        filtered = api._filter_by_permissions(mock_columns)

        # Should see all fields (permissive default)
        assert len(filtered) == len(mock_columns)

        # Verify admin-only fields are present
        field_names = {col["field"] for col in filtered}
        assert "created_by" in field_names
        assert "updated_by" in field_names

    def test_custom_permission_filtering_via_override(self, manager_user, mock_columns):
        """Custom permission logic via method override."""

        # Create subclass with custom permission logic
        class CustomAPI(MetadataAPIBase):
            def _filter_by_permissions(self, columns):
                # Custom logic: managers see financial fields, regular users don't
                if hasattr(self.user, "is_manager") and self.user.is_manager:
                    return columns  # Managers see everything

                # Non-managers: hide financial fields
                return [c for c in columns if c.get("group") != "Financial"]

        # Test with manager
        api_manager = CustomAPI()
        api_manager.user = manager_user
        filtered_manager = api_manager._filter_by_permissions(mock_columns)

        # Manager sees all fields
        assert len(filtered_manager) == len(mock_columns)

        # Test with regular user
        api_regular = CustomAPI()
        api_regular.user = MockUser(is_superuser=False, is_manager=False)
        filtered_regular = api_regular._filter_by_permissions(mock_columns)

        # Regular user doesn't see Financial group
        field_names = {col["field"] for col in filtered_regular}
        assert "value" not in field_names  # Financial field hidden
        assert "name" in field_names  # Non-financial field visible

    def test_filter_preserves_column_structure(self, admin_user, mock_columns):
        """Permission filtering preserves column metadata structure."""
        api = MetadataAPIBase()
        api.user = admin_user

        filtered = api._filter_by_permissions(mock_columns)

        # Each filtered column should have all required keys
        for col in filtered:
            assert "field" in col
            assert "label" in col
            assert "type" in col
            assert "importance" in col
            assert "sortable" in col
            assert "filterable" in col


@pytest.mark.unit
class TestColumnSorting:
    """Test column sorting logic."""

    def test_sorts_by_group_first(self):
        """Columns sorted by group first."""
        api = MetadataAPIBase()

        # Create columns with different groups
        columns = [
            {"field": "created_at", "group": "Timeline", "importance": "tertiary"},
            {"field": "value", "group": "Financial", "importance": "secondary"},
            {"field": "name", "group": "Basic Info", "importance": "primary"},
            {"field": "notes", "group": "Details", "importance": "tertiary"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Verify group order: Basic Info → Financial → Timeline → Details
        groups = [col["group"] for col in sorted_cols]
        assert groups == ["Basic Info", "Financial", "Timeline", "Details"]

    def test_sorts_by_importance_within_group(self):
        """Columns sorted by importance within group."""
        api = MetadataAPIBase()

        # Create columns in same group with different importance
        columns = [
            {"field": "description", "group": "Basic Info", "importance": "tertiary"},
            {"field": "status", "group": "Basic Info", "importance": "secondary"},
            {"field": "name", "group": "Basic Info", "importance": "primary"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Verify importance order within group: primary → secondary → tertiary
        importance = [col["importance"] for col in sorted_cols]
        assert importance == ["primary", "secondary", "tertiary"]

    def test_sorts_by_name_as_tiebreaker(self):
        """Columns sorted by name as tiebreaker."""
        api = MetadataAPIBase()

        # Create columns with same group and importance
        columns = [
            {"field": "zebra", "group": "Basic Info", "importance": "secondary"},
            {"field": "alpha", "group": "Basic Info", "importance": "secondary"},
            {"field": "middle", "group": "Basic Info", "importance": "secondary"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Verify alphabetical order by field name
        field_names = [col["field"] for col in sorted_cols]
        assert field_names == ["alpha", "middle", "zebra"]

    def test_sorts_handles_missing_group(self):
        """Sorting handles missing group (None) correctly."""
        api = MetadataAPIBase()

        # Create columns with and without groups
        columns = [
            {"field": "ungrouped", "group": None, "importance": "secondary"},
            {"field": "name", "group": "Basic Info", "importance": "secondary"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Ungrouped fields should come last
        assert sorted_cols[0]["field"] == "name"
        assert sorted_cols[1]["field"] == "ungrouped"

    def test_sorts_handles_missing_importance(self):
        """Sorting handles missing importance (defaults to secondary)."""
        api = MetadataAPIBase()

        # Create columns without importance set
        columns = [
            {"field": "b_field", "group": "Basic Info"},  # No importance
            {"field": "a_field", "group": "Basic Info", "importance": "primary"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Primary should come before default (secondary)
        assert sorted_cols[0]["field"] == "a_field"
        assert sorted_cols[1]["field"] == "b_field"

    def test_custom_sorting_via_override(self):
        """Custom sorting logic via method override."""

        # Create subclass with custom sorting
        class CustomAPI(MetadataAPIBase):
            def _sort_columns(self, columns):
                # Custom: just reverse alphabetical by field name
                return sorted(columns, key=lambda c: c["field"], reverse=True)

        api = CustomAPI()
        columns = [
            {"field": "alpha"},
            {"field": "zebra"},
            {"field": "middle"},
        ]

        sorted_cols = api._sort_columns(columns)

        # Verify custom reverse alphabetical sorting
        field_names = [col["field"] for col in sorted_cols]
        assert field_names == ["zebra", "middle", "alpha"]

    def test_sorts_complex_scenario(self):
        """Sorting works correctly with complex real-world scenario."""
        api = MetadataAPIBase()

        # Mix of groups, importance levels, and field names
        columns = [
            {"field": "z_field", "group": None, "importance": "tertiary"},
            {"field": "created_at", "group": "Timeline", "importance": "secondary"},
            {"field": "acv", "group": "Financial", "importance": "primary"},
            {"field": "status", "group": "Basic Info", "importance": "secondary"},
            {"field": "name", "group": "Basic Info", "importance": "primary"},
            {"field": "value", "group": "Financial", "importance": "secondary"},
            {"field": "description", "group": "Details", "importance": "tertiary"},
        ]

        sorted_cols = api._sort_columns(columns)
        field_names = [col["field"] for col in sorted_cols]

        # Expected order:
        # 1. Basic Info/primary/name
        # 2. Basic Info/secondary/status
        # 3. Financial/primary/acv
        # 4. Financial/secondary/value
        # 5. Timeline/secondary/created_at
        # 6. Details/tertiary/description
        # 7. None/tertiary/z_field
        expected = [
            "name",
            "status",
            "acv",
            "value",
            "created_at",
            "description",
            "z_field",
        ]
        assert field_names == expected


@pytest.mark.unit
class TestIntegration:
    """Test integration with introspection utility."""

    async def test_introspection_integration(self):
        """Integration with introspect_model()."""
        api = MetadataAPIBase()

        # Call get_column_metadata which should use introspection
        response = await api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Verify we got columns from introspection
        assert len(response.columns) > 0

        # Verify columns have metadata from Field definitions
        name_col = next((c for c in response.columns if c.field == "name"), None)
        assert name_col is not None
        assert name_col.label == "Name"  # Inferred from field name
        assert name_col.type == "text"  # Inferred from str type

    async def test_end_to_end_with_permissions_and_sorting(self, regular_user):
        """End-to-end metadata generation with permissions and sorting."""
        # Create API with regular user
        api = MetadataAPIBase()
        api.user = regular_user

        response = await api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Verify response structure
        assert isinstance(response, ColumnMetadataResponse)
        assert response.entity == "account"
        assert response.view == "list"

        # Verify admin fields are hidden for regular user
        field_names = {col.field for col in response.columns}
        assert "created_by" not in field_names  # Admin-only field hidden

        # Verify columns are sorted (we can't verify exact order without
        # knowing all the metadata, but we can verify it's a list)
        assert isinstance(response.columns, list)
        assert len(response.columns) > 0

    async def test_end_to_end_with_admin_user(self, admin_user):
        """End-to-end metadata generation with admin user."""
        # Create API with admin user
        api = MetadataAPIBase()
        api.user = admin_user

        response = await api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Admin should see admin-only fields
        field_names = {col.field for col in response.columns}
        assert "created_by" in field_names  # Admin-only field visible

    async def test_pipeline_order_matters(self, regular_user):
        """Verify pipeline executes in correct order: introspect → filter → sort."""

        # Create a tracking API to verify order
        call_order = []

        class TrackingAPI(MetadataAPIBase):
            def _filter_by_permissions(self, columns):
                call_order.append("filter")
                return super()._filter_by_permissions(columns)

            def _sort_columns(self, columns):
                call_order.append("sort")
                return super()._sort_columns(columns)

        api = TrackingAPI()
        api.user = regular_user

        response = await api.get_column_metadata(
            model_class=MockAccount,
            feature_name="accounts",
            entity_name="account",
            view="list",
        )

        # Verify pipeline executed in correct order
        assert call_order == ["filter", "sort"]
        assert isinstance(response, ColumnMetadataResponse)
