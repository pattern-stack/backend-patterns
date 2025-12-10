"""Tests for extensible fields mixins.

This module tests the ExtensibleFieldsMixin that adds custom field storage
to Pattern Stack models.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from pattern_stack.atoms.fields.mixins import ExtensibleFieldsMixin
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


# Test model using the mixin
class AccountWithCustomFields(BasePattern, ExtensibleFieldsMixin):
    """Test model for ExtensibleFieldsMixin."""

    __tablename__ = "test_accounts_mixin"

    class Pattern:
        """Pattern configuration."""

        entity = "test_account"
        reference_prefix = "TACC"

    name = Field(str, required=True, max_length=100, description="Account name")
    description = Field(str, nullable=True, description="Account description")


class TestExtensibleFieldsMixin:
    """Tests for ExtensibleFieldsMixin."""

    async def test_mixin_columns_exist(self, async_session: AsyncSession) -> None:
        """Test that mixin adds the three JSONB columns."""
        account = AccountWithCustomFields(name="Test Account")
        async_session.add(account)
        await async_session.commit()

        # Verify columns exist and have correct default values
        assert hasattr(account, "org_fields")
        assert hasattr(account, "user_fields")
        assert hasattr(account, "external_fields")
        assert account.org_fields == {}
        assert account.user_fields == {}
        assert account.external_fields == {}

    async def test_create_with_org_fields(self, async_session: AsyncSession) -> None:
        """Test creating instance with org_fields populated."""
        account = AccountWithCustomFields(
            name="Acme Corp",
            org_fields={"region": "West", "segment": "Enterprise"},
        )
        async_session.add(account)
        await async_session.commit()

        assert account.org_fields == {"region": "West", "segment": "Enterprise"}
        assert account.user_fields == {}
        assert account.external_fields == {}

    async def test_create_with_user_fields(self, async_session: AsyncSession) -> None:
        """Test creating instance with user_fields populated."""
        account = AccountWithCustomFields(
            name="Acme Corp",
            user_fields={"my_notes": "Call back Tuesday", "priority": "high"},
        )
        async_session.add(account)
        await async_session.commit()

        assert account.org_fields == {}
        assert account.user_fields == {
            "my_notes": "Call back Tuesday",
            "priority": "high",
        }
        assert account.external_fields == {}

    async def test_create_with_external_fields(
        self, async_session: AsyncSession
    ) -> None:
        """Test creating instance with external_fields populated."""
        account = AccountWithCustomFields(
            name="Acme Corp",
            external_fields={
                "salesforce": {"SF_Score__c": 85, "SF_Priority__c": "High"},
                "hubspot": {"HS_Lifecycle_Stage": "customer"},
            },
        )
        async_session.add(account)
        await async_session.commit()

        assert account.org_fields == {}
        assert account.user_fields == {}
        assert account.external_fields == {
            "salesforce": {"SF_Score__c": 85, "SF_Priority__c": "High"},
            "hubspot": {"HS_Lifecycle_Stage": "customer"},
        }

    async def test_create_with_all_field_types(
        self, async_session: AsyncSession
    ) -> None:
        """Test creating instance with all three field types populated."""
        account = AccountWithCustomFields(
            name="Acme Corp",
            org_fields={"region": "West"},
            user_fields={"my_notes": "Important client"},
            external_fields={"salesforce": {"SF_Score__c": 90}},
        )
        async_session.add(account)
        await async_session.commit()

        assert account.org_fields == {"region": "West"}
        assert account.user_fields == {"my_notes": "Important client"}
        assert account.external_fields == {"salesforce": {"SF_Score__c": 90}}

    async def test_get_field_value_org(self, async_session: AsyncSession) -> None:
        """Test getting org field values."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West", "segment": "Enterprise"},
        )
        async_session.add(account)
        await async_session.commit()

        assert account.get_field_value("region", source="org") == "West"
        assert account.get_field_value("segment", source="org") == "Enterprise"
        assert account.get_field_value("missing", source="org") is None

    async def test_get_field_value_user(self, async_session: AsyncSession) -> None:
        """Test getting user field values."""
        account = AccountWithCustomFields(
            name="Test",
            user_fields={"my_notes": "Follow up Friday", "priority": 1},
        )
        async_session.add(account)
        await async_session.commit()

        assert account.get_field_value("my_notes", source="user") == "Follow up Friday"
        assert account.get_field_value("priority", source="user") == 1
        assert account.get_field_value("missing", source="user") is None

    async def test_get_field_value_external(self, async_session: AsyncSession) -> None:
        """Test getting external field values with integration type."""
        account = AccountWithCustomFields(
            name="Test",
            external_fields={
                "salesforce": {"SF_Score__c": 85, "SF_Priority__c": "High"},
                "hubspot": {"HS_Stage": "customer"},
            },
        )
        async_session.add(account)
        await async_session.commit()

        # Salesforce fields
        assert (
            account.get_field_value("SF_Score__c", source="external:salesforce") == 85
        )
        assert (
            account.get_field_value("SF_Priority__c", source="external:salesforce")
            == "High"
        )

        # HubSpot fields
        assert (
            account.get_field_value("HS_Stage", source="external:hubspot") == "customer"
        )

        # Missing fields
        assert account.get_field_value("missing", source="external:salesforce") is None
        assert account.get_field_value("SF_Score__c", source="external:hubspot") is None

    async def test_get_field_value_default_source(
        self, async_session: AsyncSession
    ) -> None:
        """Test that default source is 'org'."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West"},
        )
        async_session.add(account)
        await async_session.commit()

        # Default source should be 'org'
        assert account.get_field_value("region") == "West"

    async def test_set_field_value_org(self, async_session: AsyncSession) -> None:
        """Test setting org field values."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        account.set_field_value("region", "East", source="org")
        account.set_field_value("segment", "SMB", source="org")
        await async_session.commit()

        assert account.org_fields == {"region": "East", "segment": "SMB"}

    async def test_set_field_value_user(self, async_session: AsyncSession) -> None:
        """Test setting user field values."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        account.set_field_value("my_notes", "Important", source="user")
        account.set_field_value("priority", 5, source="user")
        await async_session.commit()

        assert account.user_fields == {"my_notes": "Important", "priority": 5}

    async def test_set_field_value_external(self, async_session: AsyncSession) -> None:
        """Test setting external field values."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        account.set_field_value("SF_Score__c", 90, source="external:salesforce")
        account.set_field_value("SF_Priority__c", "High", source="external:salesforce")
        account.set_field_value("HS_Stage", "lead", source="external:hubspot")
        await async_session.commit()

        assert account.external_fields == {
            "salesforce": {"SF_Score__c": 90, "SF_Priority__c": "High"},
            "hubspot": {"HS_Stage": "lead"},
        }

    async def test_set_field_value_default_source(
        self, async_session: AsyncSession
    ) -> None:
        """Test that default source is 'org' for set_field_value."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        account.set_field_value("region", "West")
        await async_session.commit()

        assert account.org_fields == {"region": "West"}

    async def test_update_existing_field_value(
        self, async_session: AsyncSession
    ) -> None:
        """Test updating an existing field value."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West"},
        )
        async_session.add(account)
        await async_session.commit()

        # Update the value
        account.set_field_value("region", "East", source="org")
        await async_session.commit()

        assert account.org_fields == {"region": "East"}

    async def test_get_all_custom_fields_empty(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_all_custom_fields with no custom fields."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        all_fields = account.get_all_custom_fields()
        assert all_fields == {
            "org": {},
            "user": {},
            "external": {},
        }

    async def test_get_all_custom_fields_with_data(
        self, async_session: AsyncSession
    ) -> None:
        """Test get_all_custom_fields with all types populated."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West", "segment": "Enterprise"},
            user_fields={"my_notes": "Important", "priority": 1},
            external_fields={
                "salesforce": {"SF_Score__c": 85},
                "hubspot": {"HS_Stage": "customer"},
            },
        )
        async_session.add(account)
        await async_session.commit()

        all_fields = account.get_all_custom_fields()
        assert all_fields == {
            "org": {"region": "West", "segment": "Enterprise"},
            "user": {"my_notes": "Important", "priority": 1},
            "external": {
                "salesforce": {"SF_Score__c": 85},
                "hubspot": {"HS_Stage": "customer"},
            },
        }

    async def test_field_value_types(self, async_session: AsyncSession) -> None:
        """Test that various value types are supported."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={
                "text": "string value",
                "number": 42,
                "float": 3.14,
                "boolean": True,
                "null": None,
                "list": [1, 2, 3],
                "dict": {"nested": "value"},
            },
        )
        async_session.add(account)
        await async_session.commit()

        assert account.get_field_value("text", source="org") == "string value"
        assert account.get_field_value("number", source="org") == 42
        assert account.get_field_value("float", source="org") == 3.14
        assert account.get_field_value("boolean", source="org") is True
        assert account.get_field_value("null", source="org") is None
        assert account.get_field_value("list", source="org") == [1, 2, 3]
        assert account.get_field_value("dict", source="org") == {"nested": "value"}

    async def test_external_field_namespace_isolation(
        self, async_session: AsyncSession
    ) -> None:
        """Test that external fields are properly namespaced by integration."""
        account = AccountWithCustomFields(
            name="Test",
            external_fields={
                "salesforce": {"Score": 85},
                "hubspot": {"Score": 70},
            },
        )
        async_session.add(account)
        await async_session.commit()

        # Same field name but different integrations should be isolated
        assert account.get_field_value("Score", source="external:salesforce") == 85
        assert account.get_field_value("Score", source="external:hubspot") == 70

    async def test_persistence_after_commit(self, async_session: AsyncSession) -> None:
        """Test that custom fields persist after commit and refetch."""
        from sqlalchemy import select

        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West"},
        )
        async_session.add(account)
        await async_session.commit()

        account_id = account.id

        # Clear session to force reload from database
        await async_session.close()

        # Refetch from database using the same session
        stmt = select(AccountWithCustomFields).where(
            AccountWithCustomFields.id == account_id
        )
        result = await async_session.execute(stmt)
        refetched = result.scalar_one()

        assert refetched is not None
        assert refetched.org_fields == {"region": "West"}

    async def test_set_field_value_persists_after_reload(
        self, async_session: AsyncSession
    ) -> None:
        """Test that set_field_value mutations persist after commit and reload.

        This is the critical test that catches the SQLAlchemy JSON mutation tracking bug.
        In-place dict mutations (dict[key] = value) are not detected by SQLAlchemy
        unless the column uses MutableDict or flag_modified() is called.
        """
        from sqlalchemy import select

        # Create and persist initial entity
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()
        account_id = account.id

        # Mutate via set_field_value (this is the bug scenario)
        account.set_field_value("region", "East", source="org")
        account.set_field_value("segment", "SMB", source="org")
        account.set_field_value("my_notes", "Important", source="user")
        account.set_field_value("SF_Score", 85, source="external:salesforce")
        await async_session.commit()

        # CRITICAL: Reload from database to verify persistence
        # This is what the original tests were missing
        async_session.expire_all()  # Synchronous method
        stmt = select(AccountWithCustomFields).where(
            AccountWithCustomFields.id == account_id
        )
        result = await async_session.execute(stmt)
        reloaded = result.scalar_one()

        # These assertions will FAIL without MutableDict fix
        assert reloaded.org_fields == {"region": "East", "segment": "SMB"}
        assert reloaded.user_fields == {"my_notes": "Important"}
        assert reloaded.external_fields == {"salesforce": {"SF_Score": 85}}

    async def test_invalid_source_type(self, async_session: AsyncSession) -> None:
        """Test that invalid source types return None."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"region": "West"},
        )
        async_session.add(account)
        await async_session.commit()

        # Invalid source should return None
        assert account.get_field_value("region", source="invalid") is None
        assert (
            account.get_field_value("region", source="external") is None
        )  # Missing integration type

    async def test_multiple_external_integrations(
        self, async_session: AsyncSession
    ) -> None:
        """Test working with multiple external integrations."""
        account = AccountWithCustomFields(name="Test")
        async_session.add(account)
        await async_session.commit()

        # Add fields from multiple integrations
        account.set_field_value("SF_Field", "sf_value", source="external:salesforce")
        account.set_field_value("HS_Field", "hs_value", source="external:hubspot")
        account.set_field_value("ZD_Field", "zd_value", source="external:zendesk")
        await async_session.commit()

        assert account.external_fields == {
            "salesforce": {"SF_Field": "sf_value"},
            "hubspot": {"HS_Field": "hs_value"},
            "zendesk": {"ZD_Field": "zd_value"},
        }

    async def test_mixed_operations(self, async_session: AsyncSession) -> None:
        """Test mixed get/set operations across all sources."""
        account = AccountWithCustomFields(
            name="Test",
            org_fields={"initial_org": "value1"},
        )
        async_session.add(account)
        await async_session.commit()

        # Mix of reads and writes
        account.set_field_value("new_org", "value2", source="org")
        account.set_field_value("user_field", "value3", source="user")
        account.set_field_value("ext_field", "value4", source="external:salesforce")

        assert account.get_field_value("initial_org", source="org") == "value1"
        assert account.get_field_value("new_org", source="org") == "value2"
        assert account.get_field_value("user_field", source="user") == "value3"
        assert (
            account.get_field_value("ext_field", source="external:salesforce")
            == "value4"
        )

        await async_session.commit()

        # Verify all persisted
        all_fields = account.get_all_custom_fields()
        assert all_fields["org"] == {"initial_org": "value1", "new_org": "value2"}
        assert all_fields["user"] == {"user_field": "value3"}
        assert all_fields["external"] == {"salesforce": {"ext_field": "value4"}}
