"""Tests for field definition router factory."""

from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.api.routers.fields import create_field_router
from pattern_stack.atoms.fields.models import FieldDefinition
from pattern_stack.atoms.fields.types import FieldType, SourceType
from pattern_stack.atoms.patterns import BasePattern, Field


@pytest.fixture
def app(db: AsyncSession) -> FastAPI:
    """Create FastAPI app with field router for testing.

    This demonstrates using db_dependency parameter for clean injection,
    which is the preferred approach for testcontainers and custom setups.
    """
    app = FastAPI()

    # Create a custom db dependency that yields our test session
    async def test_get_db():
        yield db

    # Create router with custom db_dependency - no need for dependency_overrides!
    router = create_field_router(
        "account",
        prefix="/accounts/fields",
        db_dependency=test_get_db,
    )

    app.include_router(router)

    return app


@pytest.fixture
async def client(app: FastAPI) -> AsyncClient:
    """Create async HTTP client for testing."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
async def sample_org_field(db: AsyncSession) -> FieldDefinition:
    """Create a sample org-level field definition."""
    org_id = uuid4()
    field_def = FieldDefinition(
        source_type=SourceType.ORG,
        source_id=org_id,
        entity_type="account",
        field_name="region",
        field_type=FieldType.SELECT,
        choices=["West", "East", "Central"],
        ui_metadata={"label": "Sales Region", "importance": "high"},
        required=True,
        display_order=1,
    )
    db.add(field_def)
    await db.commit()
    await db.refresh(field_def)
    return field_def


@pytest.mark.unit
class TestCreateFieldRouter:
    """Test create_field_router factory function."""

    def test_creates_router(self) -> None:
        """Test that factory creates an APIRouter."""
        from fastapi import APIRouter

        router = create_field_router("account")
        assert isinstance(router, APIRouter)

    def test_router_has_correct_prefix(self) -> None:
        """Test router has correct prefix."""
        router = create_field_router("account", prefix="/custom/prefix")
        assert router.prefix == "/custom/prefix"

    def test_router_has_correct_tags(self) -> None:
        """Test router has correct default tags."""
        router = create_field_router("account")
        assert router.tags == ["account-fields"]

    def test_router_has_custom_tags(self) -> None:
        """Test router accepts custom tags."""
        router = create_field_router("account", tags=["custom", "tags"])
        assert router.tags == ["custom", "tags"]

    def test_router_has_endpoints(self) -> None:
        """Test router has the expected endpoints."""
        router = create_field_router("account", prefix="/fields")
        assert len(router.routes) > 0

        # Check route paths exist (include the prefix)
        route_paths = {route.path for route in router.routes}
        expected_paths = {
            "/fields/",  # List and Create
            "/fields/{field_id}",  # Get, Update, Delete
            "/fields/metadata",  # Get metadata
        }
        assert expected_paths.issubset(route_paths)

    def test_router_accepts_custom_db_dependency(self) -> None:
        """Test router accepts custom db_dependency parameter.

        This is essential for testcontainers and custom database setups
        where consumers can't rely on DATABASE_URL environment variable.
        """

        async def custom_get_db():
            # This would yield a custom session in real usage
            yield None

        router = create_field_router(
            "account",
            prefix="/fields",
            db_dependency=custom_get_db,
        )
        assert router is not None
        # Router should have routes configured
        assert len(router.routes) > 0

    def test_router_uses_default_get_db_when_not_provided(self) -> None:
        """Test router uses Pattern Stack's get_db when db_dependency is None."""
        # This should not raise - uses default get_db
        router = create_field_router("account", prefix="/fields")
        assert router is not None


@pytest.mark.integration
@pytest.mark.postgres
class TestListFieldDefinitions:
    """Test listing field definitions."""

    async def test_list_empty(self, client: AsyncClient) -> None:
        """Test listing when no fields exist."""
        response = await client.get("/accounts/fields/")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 0

    async def test_list_with_fields(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test listing with existing fields."""
        response = await client.get("/accounts/fields/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["field_name"] == "region"
        assert data[0]["field_type"] == "select"

    async def test_list_filter_by_source_type(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test filtering by source type."""
        # Add a user field
        user_id = uuid4()
        user_field = FieldDefinition(
            source_type=SourceType.USER,
            source_id=user_id,
            entity_type="account",
            field_name="my_notes",
            field_type=FieldType.TEXTAREA,
        )
        db.add(user_field)
        await db.commit()

        # Filter by org
        response = await client.get("/accounts/fields/?source_type=org")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["field_name"] == "region"

        # Filter by user
        response = await client.get("/accounts/fields/?source_type=user")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["field_name"] == "my_notes"

    async def test_list_filter_by_source_id(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test filtering by source ID."""
        source_id = str(sample_org_field.source_id)

        response = await client.get(f"/accounts/fields/?source_id={source_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

        # Different source_id should return empty
        other_id = str(uuid4())
        response = await client.get(f"/accounts/fields/?source_id={other_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0

    async def test_list_filter_invalid_source_id(self, client: AsyncClient) -> None:
        """Test filtering with invalid source_id format."""
        response = await client.get("/accounts/fields/?source_id=invalid-uuid")
        assert response.status_code == 400
        assert "Invalid source_id format" in response.json()["detail"]

    async def test_list_filter_by_is_active(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test filtering by is_active status."""
        # Deactivate the sample field
        sample_org_field.is_active = False
        await db.commit()

        # Default should not return inactive
        response = await client.get("/accounts/fields/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 0

        # Explicitly request inactive
        response = await client.get("/accounts/fields/?is_active=false")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1


@pytest.mark.integration
@pytest.mark.postgres
class TestCreateFieldDefinition:
    """Test creating field definitions."""

    async def test_create_valid_field(self, client: AsyncClient) -> None:
        """Test creating a valid field definition."""
        org_id = str(uuid4())
        payload = {
            "source_type": "org",
            "source_id": org_id,
            "entity_type": "account",
            "field_name": "industry",
            "field_type": "select",
            "choices": ["Technology", "Finance", "Healthcare"],
            "ui_metadata": {"label": "Industry", "importance": "medium"},
            "required": False,
        }

        response = await client.post("/accounts/fields/", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["field_name"] == "industry"
        assert data["field_type"] == "select"
        assert data["choices"] == ["Technology", "Finance", "Healthcare"]
        assert "id" in data

    async def test_create_wrong_entity_type(self, client: AsyncClient) -> None:
        """Test creating field with wrong entity_type."""
        org_id = str(uuid4())
        payload = {
            "source_type": "org",
            "source_id": org_id,
            "entity_type": "contact",  # Wrong entity type
            "field_name": "test_field",
            "field_type": "text",
        }

        response = await client.post("/accounts/fields/", json=payload)
        assert response.status_code == 400
        assert "entity_type must be 'account'" in response.json()["detail"]

    async def test_create_duplicate_field(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test creating a duplicate field definition."""
        payload = {
            "source_type": "org",
            "source_id": str(sample_org_field.source_id),
            "entity_type": "account",
            "field_name": "region",  # Duplicate field name
            "field_type": "select",
        }

        response = await client.post("/accounts/fields/", json=payload)
        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    async def test_create_reserved_field_name(self, client: AsyncClient) -> None:
        """Test creating field with reserved name."""
        org_id = str(uuid4())
        payload = {
            "source_type": "org",
            "source_id": org_id,
            "entity_type": "account",
            "field_name": "id",  # Reserved name
            "field_type": "text",
        }

        response = await client.post("/accounts/fields/", json=payload)
        assert response.status_code == 422  # Validation error


@pytest.mark.integration
@pytest.mark.postgres
class TestGetFieldDefinition:
    """Test getting a specific field definition."""

    async def test_get_existing_field(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test getting an existing field definition."""
        field_id = str(sample_org_field.id)

        response = await client.get(f"/accounts/fields/{field_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == field_id
        assert data["field_name"] == "region"

    async def test_get_nonexistent_field(self, client: AsyncClient) -> None:
        """Test getting a non-existent field definition."""
        field_id = str(uuid4())

        response = await client.get(f"/accounts/fields/{field_id}")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"]

    async def test_get_invalid_field_id(self, client: AsyncClient) -> None:
        """Test getting field with invalid ID format."""
        response = await client.get("/accounts/fields/invalid-uuid")
        assert response.status_code == 400
        assert "Invalid field_id format" in response.json()["detail"]


@pytest.mark.integration
@pytest.mark.postgres
class TestUpdateFieldDefinition:
    """Test updating field definitions."""

    async def test_update_field(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test updating a field definition."""
        field_id = str(sample_org_field.id)
        payload = {
            "ui_metadata": {"label": "Updated Region", "importance": "critical"},
            "required": False,
        }

        response = await client.patch(f"/accounts/fields/{field_id}", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["ui_metadata"]["label"] == "Updated Region"
        assert data["required"] is False

    async def test_update_nonexistent_field(self, client: AsyncClient) -> None:
        """Test updating a non-existent field."""
        field_id = str(uuid4())
        payload = {"required": False}

        response = await client.patch(f"/accounts/fields/{field_id}", json=payload)
        assert response.status_code == 404

    async def test_update_invalid_field_id(self, client: AsyncClient) -> None:
        """Test updating with invalid field ID."""
        payload = {"required": False}

        response = await client.patch("/accounts/fields/invalid-uuid", json=payload)
        assert response.status_code == 400
        assert "Invalid field_id format" in response.json()["detail"]


@pytest.mark.integration
@pytest.mark.postgres
class TestDeactivateFieldDefinition:
    """Test deactivating field definitions."""

    async def test_deactivate_field(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test deactivating a field definition."""
        field_id = str(sample_org_field.id)

        response = await client.delete(f"/accounts/fields/{field_id}")
        assert response.status_code == 204

        # Verify field is deactivated
        await db.refresh(sample_org_field)
        assert sample_org_field.is_active is False

    async def test_deactivate_nonexistent_field(self, client: AsyncClient) -> None:
        """Test deactivating a non-existent field."""
        field_id = str(uuid4())

        response = await client.delete(f"/accounts/fields/{field_id}")
        assert response.status_code == 404

    async def test_deactivate_invalid_field_id(self, client: AsyncClient) -> None:
        """Test deactivating with invalid field ID."""
        response = await client.delete("/accounts/fields/invalid-uuid")
        assert response.status_code == 400


@pytest.mark.integration
@pytest.mark.postgres
class TestGetExtendedMetadata:
    """Test getting extended metadata."""

    async def test_get_metadata_without_model_class(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test getting metadata without model class (custom fields only)."""
        source_id = str(sample_org_field.source_id)

        response = await client.get(f"/accounts/fields/metadata?source_id={source_id}")
        assert response.status_code == 200
        data = response.json()

        assert data["entity"] == "account"
        assert data["view"] == "list"
        assert "columns" in data
        assert "by_source" in data
        assert len(data["by_source"]["org"]) == 1
        assert data["by_source"]["org"][0]["field"] == "region"

    async def test_get_metadata_invalid_source_id(self, client: AsyncClient) -> None:
        """Test getting metadata with invalid source_id."""
        response = await client.get("/accounts/fields/metadata?source_id=invalid-uuid")
        assert response.status_code == 400
        assert "Invalid source_id format" in response.json()["detail"]

    async def test_get_metadata_invalid_user_id(self, client: AsyncClient) -> None:
        """Test getting metadata with invalid user_id."""
        source_id = str(uuid4())
        response = await client.get(
            f"/accounts/fields/metadata?source_id={source_id}&user_id=invalid-uuid"
        )
        assert response.status_code == 400
        assert "Invalid user_id format" in response.json()["detail"]

    async def test_get_metadata_with_user_fields(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test getting metadata with user-specific fields."""
        source_id = str(sample_org_field.source_id)
        user_id = uuid4()

        # Add user field
        user_field = FieldDefinition(
            source_type=SourceType.USER,
            source_id=user_id,
            entity_type="account",
            field_name="my_rating",
            field_type=FieldType.NUMBER,
        )
        db.add(user_field)
        await db.commit()

        response = await client.get(
            f"/accounts/fields/metadata?source_id={source_id}&user_id={user_id}"
        )
        assert response.status_code == 200
        data = response.json()

        assert len(data["by_source"]["org"]) == 1
        assert len(data["by_source"]["user"]) == 1
        assert data["by_source"]["user"][0]["field"] == "my_rating"

    async def test_get_metadata_with_external_fields(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test getting metadata with external integration fields."""
        source_id = str(sample_org_field.source_id)

        # Add external field
        ext_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=sample_org_field.source_id,
            entity_type="account",
            field_name="sf_account_name",
            field_type=FieldType.TEXT,
            integration_type="salesforce",
            external_field_id="Name",
        )
        db.add(ext_field)
        await db.commit()

        response = await client.get(
            f"/accounts/fields/metadata?source_id={source_id}&integration_types=salesforce"
        )
        assert response.status_code == 200
        data = response.json()

        assert "salesforce" in data["by_source"]["external"]
        assert len(data["by_source"]["external"]["salesforce"]) == 1
        assert (
            data["by_source"]["external"]["salesforce"][0]["field"] == "sf_account_name"
        )

    async def test_get_metadata_with_multiple_integrations(
        self, client: AsyncClient, sample_org_field: FieldDefinition, db: AsyncSession
    ) -> None:
        """Test getting metadata with multiple integration types."""
        source_id = str(sample_org_field.source_id)

        # Add Salesforce field
        sf_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=sample_org_field.source_id,
            entity_type="account",
            field_name="sf_field",
            field_type=FieldType.TEXT,
            integration_type="salesforce",
        )
        db.add(sf_field)

        # Add HubSpot field
        hs_field = FieldDefinition(
            source_type=SourceType.EXTERNAL,
            source_id=sample_org_field.source_id,
            entity_type="account",
            field_name="hs_field",
            field_type=FieldType.TEXT,
            integration_type="hubspot",
        )
        db.add(hs_field)
        await db.commit()

        response = await client.get(
            f"/accounts/fields/metadata?source_id={source_id}&integration_types=salesforce,hubspot"
        )
        assert response.status_code == 200
        data = response.json()

        assert "salesforce" in data["by_source"]["external"]
        assert "hubspot" in data["by_source"]["external"]
        assert len(data["by_source"]["external"]["salesforce"]) == 1
        assert len(data["by_source"]["external"]["hubspot"]) == 1


# Mock user class for testing auth-aware metadata
class MockAuthUser:
    """Mock user for auth dependency testing."""

    def __init__(self, user_id: UUID | None = None, org_id: UUID | None = None) -> None:
        self.id = user_id or uuid4()
        self.org_id = org_id if org_id is not None else uuid4()


# Test model for model_class testing (not prefixed with "Test" to avoid pytest collection)
class AccountFieldsTestModel(BasePattern):
    """Simple test model for model_class introspection."""

    __tablename__ = "account_fields_test_model"

    name = Field(str, required=True, max_length=255, ui_visible=True)
    email = Field(str, nullable=True, ui_visible=True)


@pytest.fixture
def app_with_auth(db: AsyncSession) -> FastAPI:
    """Create FastAPI app with auth-enabled field router."""
    app = FastAPI()
    mock_user = MockAuthUser()

    async def test_get_db():
        yield db

    async def mock_get_current_user() -> MockAuthUser:
        return mock_user

    # Store mock_user on app for test access
    app.state.mock_user = mock_user

    router = create_field_router(
        "account",
        prefix="/accounts/fields",
        db_dependency=test_get_db,
        auth_dependency=mock_get_current_user,
    )

    app.include_router(router)
    return app


@pytest.fixture
async def client_with_auth(app_with_auth: FastAPI) -> AsyncClient:
    """Create async HTTP client for auth-aware testing."""
    transport = ASGITransport(app=app_with_auth)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.mark.integration
@pytest.mark.postgres
class TestAuthAwareMetadata:
    """Test auth-aware metadata endpoint."""

    async def test_metadata_without_params_uses_auth_context(
        self, app_with_auth: FastAPI, client_with_auth: AsyncClient, db: AsyncSession
    ) -> None:
        """Test metadata endpoint resolves user context from auth dependency."""
        # Get the mock user from app state
        mock_user = app_with_auth.state.mock_user

        # Create org field for user's org
        org_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=mock_user.org_id,
            entity_type="account",
            field_name="org_custom_field",
            field_type=FieldType.TEXT,
        )
        db.add(org_field)

        # Create user field for current user
        user_field = FieldDefinition(
            source_type=SourceType.USER,
            source_id=mock_user.id,
            entity_type="account",
            field_name="user_custom_field",
            field_type=FieldType.TEXT,
        )
        db.add(user_field)
        await db.commit()

        # Call metadata without any params - should resolve from auth
        response = await client_with_auth.get("/accounts/fields/metadata")
        assert response.status_code == 200
        data = response.json()

        # Should have org fields from user's org
        assert len(data["by_source"]["org"]) == 1
        assert data["by_source"]["org"][0]["field"] == "org_custom_field"

        # Should have user fields from current user
        assert len(data["by_source"]["user"]) == 1
        assert data["by_source"]["user"][0]["field"] == "user_custom_field"

    async def test_metadata_explicit_params_override_auth(
        self, app_with_auth: FastAPI, client_with_auth: AsyncClient, db: AsyncSession
    ) -> None:
        """Test explicit params override auth-derived values."""
        # Get the mock user from app state
        mock_user = app_with_auth.state.mock_user

        # Create org field for a different org
        other_org_id = uuid4()
        other_org_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=other_org_id,
            entity_type="account",
            field_name="other_org_field",
            field_type=FieldType.TEXT,
        )
        db.add(other_org_field)

        # Create org field for user's org
        user_org_field = FieldDefinition(
            source_type=SourceType.ORG,
            source_id=mock_user.org_id,
            entity_type="account",
            field_name="user_org_field",
            field_type=FieldType.TEXT,
        )
        db.add(user_org_field)
        await db.commit()

        # Call with explicit source_id - should override auth context
        response = await client_with_auth.get(
            f"/accounts/fields/metadata?source_id={other_org_id}"
        )
        assert response.status_code == 200
        data = response.json()

        # Should have org fields from the explicit source_id, not user's org
        assert len(data["by_source"]["org"]) == 1
        assert data["by_source"]["org"][0]["field"] == "other_org_field"

    async def test_metadata_user_without_org_still_gets_user_fields(
        self, db: AsyncSession
    ) -> None:
        """Test user without org_id still gets user-specific fields."""
        app = FastAPI()
        # Create user without org_id
        user_without_org = MockAuthUser(org_id=None)

        async def test_get_db():
            yield db

        async def mock_get_current_user() -> MockAuthUser:
            return user_without_org

        router = create_field_router(
            "account",
            prefix="/accounts/fields",
            db_dependency=test_get_db,
            auth_dependency=mock_get_current_user,
        )
        app.include_router(router)

        # Create user field
        user_field = FieldDefinition(
            source_type=SourceType.USER,
            source_id=user_without_org.id,
            entity_type="account",
            field_name="personal_field",
            field_type=FieldType.TEXT,
        )
        db.add(user_field)
        await db.commit()

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/accounts/fields/metadata")
            assert response.status_code == 200
            data = response.json()

            # Should have user fields
            assert len(data["by_source"]["user"]) == 1
            assert data["by_source"]["user"][0]["field"] == "personal_field"

            # Should have empty org fields (no org_id)
            assert len(data["by_source"]["org"]) == 0


@pytest.mark.integration
@pytest.mark.postgres
class TestMetadataBackwardsCompatibility:
    """Test backwards compatibility of metadata endpoint."""

    async def test_metadata_requires_source_id_without_auth(
        self, client: AsyncClient
    ) -> None:
        """Test source_id is required when no auth dependency configured."""
        # The default fixture doesn't have auth_dependency
        response = await client.get("/accounts/fields/metadata")
        assert (
            response.status_code == 422
        )  # FastAPI validation error for required param

    async def test_metadata_works_with_explicit_source_id(
        self, client: AsyncClient, sample_org_field: FieldDefinition
    ) -> None:
        """Test original API contract still works."""
        source_id = str(sample_org_field.source_id)

        response = await client.get(f"/accounts/fields/metadata?source_id={source_id}")
        assert response.status_code == 200
        data = response.json()

        assert len(data["by_source"]["org"]) == 1
        assert data["by_source"]["org"][0]["field"] == "region"


@pytest.mark.unit
class TestCreateFieldRouterWithAuth:
    """Test create_field_router with auth_dependency parameter."""

    def test_router_accepts_auth_dependency(self) -> None:
        """Test router accepts auth_dependency parameter."""

        async def mock_auth():
            return MockAuthUser()

        router = create_field_router(
            "account",
            prefix="/fields",
            auth_dependency=mock_auth,
        )
        assert router is not None
        assert len(router.routes) > 0

    def test_router_metadata_endpoint_path_exists_with_auth(self) -> None:
        """Test metadata endpoint exists when auth is configured."""

        async def mock_auth():
            return MockAuthUser()

        router = create_field_router(
            "account",
            prefix="/fields",
            auth_dependency=mock_auth,
        )

        route_paths = {route.path for route in router.routes}
        assert "/fields/metadata" in route_paths


@pytest.mark.integration
@pytest.mark.postgres
class TestMetadataWithModelClass:
    """Test metadata endpoint with model_class parameter."""

    async def test_metadata_user_without_org_with_model_class(
        self, db: AsyncSession
    ) -> None:
        """Test user without org_id with model_class still gets system fields.

        This test specifically covers the code path where:
        - auth_dependency is configured
        - model_class is provided
        - User has no org_id (source_uuid is None)

        This triggers introspect_model() to generate system fields without
        requiring source_id.
        """
        app = FastAPI()
        # Create user without org_id
        user_without_org = MockAuthUser(org_id=None)

        async def test_get_db():
            yield db

        async def mock_get_current_user() -> MockAuthUser:
            return user_without_org

        # Create router WITH model_class - this triggers the code path
        # that previously had a broken import
        router = create_field_router(
            "account",
            prefix="/accounts/fields",
            db_dependency=test_get_db,
            auth_dependency=mock_get_current_user,
            model_class=AccountFieldsTestModel,
        )
        app.include_router(router)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/accounts/fields/metadata")
            assert response.status_code == 200
            data = response.json()

            # Should have system fields from model_class introspection
            assert len(data["by_source"]["system"]) > 0
            system_field_names = [f["field"] for f in data["by_source"]["system"]]
            # AccountFieldsTestModel has 'name' and 'email' fields (plus inherited 'id')
            assert "name" in system_field_names
            assert "email" in system_field_names

            # Should have empty org fields (no org_id)
            assert len(data["by_source"]["org"]) == 0
