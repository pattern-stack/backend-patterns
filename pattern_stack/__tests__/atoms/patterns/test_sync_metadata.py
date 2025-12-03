"""Tests for sync metadata configuration on Pattern and Field classes.

Tests SYNC-001 implementation: sync_exclude, owner_only, local_first,
field_groups, and role_permissions configuration.
"""

from decimal import Decimal
from typing import ClassVar

import pytest

from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


class TestFieldSyncMetadata:
    """Test sync metadata on Field class."""

    def test_field_sync_exclude_stored_in_column_info(self) -> None:
        """sync_exclude=True should appear in Column.info."""
        field = Field(str, sync_exclude=True)
        column = field.to_column("notes")
        assert column.info.get("sync", {}).get("exclude") is True

    def test_field_owner_only_stored_in_column_info(self) -> None:
        """owner_only=True should appear in Column.info."""
        field = Field(Decimal, owner_only=True)
        column = field.to_column("credit_limit")
        assert column.info.get("rbac", {}).get("owner_only") is True

    def test_field_defaults_no_sync_metadata(self) -> None:
        """Default field should have no sync/rbac metadata."""
        field = Field(str)
        column = field.to_column("name")
        assert "sync" not in column.info
        assert "rbac" not in column.info

    def test_field_both_sync_and_rbac_metadata(self) -> None:
        """Field can have both sync and rbac metadata."""
        field = Field(str, sync_exclude=True, owner_only=True)
        column = field.to_column("secret_field")
        assert column.info.get("sync", {}).get("exclude") is True
        assert column.info.get("rbac", {}).get("owner_only") is True

    def test_field_sync_metadata_with_ui_metadata(self) -> None:
        """Sync metadata coexists with UI metadata."""
        field = Field(str, sync_exclude=True, ui_label="Test Field")
        column = field.to_column("test")
        assert column.info.get("sync", {}).get("exclude") is True
        assert column.info.get("ui", {}).get("ui_label") == "Test Field"


class TestPatternConfigValidation:
    """Test Pattern inner class validation for sync configuration."""

    def test_local_first_must_be_bool(self) -> None:
        """local_first must be boolean."""
        with pytest.raises(ValueError, match="must be bool"):

            class Bad(BasePattern):
                __tablename__ = "bad_local_first"

                class Pattern:
                    entity = "bad"
                    local_first = "yes"  # Wrong type

    def test_local_first_accepts_true(self) -> None:
        """local_first=True is valid."""

        class Good(BasePattern):
            __tablename__ = "good_local_first_true"

            class Pattern:
                entity = "good"
                local_first = True

        assert Good.Pattern.local_first is True

    def test_local_first_accepts_false(self) -> None:
        """local_first=False is valid (default safe mode)."""

        class Good(BasePattern):
            __tablename__ = "good_local_first_false"

            class Pattern:
                entity = "good"
                local_first = False

        assert Good.Pattern.local_first is False

    def test_field_groups_validates_structure(self) -> None:
        """field_groups must be dict[str, list[str]]."""
        with pytest.raises(ValueError):

            class BadFieldGroupsType(BasePattern):
                __tablename__ = "bad_field_groups_type"

                class Pattern:
                    entity = "bad_field_groups_type"
                    field_groups = ["not", "a", "dict"]  # noqa: RUF012

    def test_field_groups_validates_list_values(self) -> None:
        """field_groups values must be lists."""
        with pytest.raises(ValueError, match="must be a list"):

            class BadFieldGroupsListValues(BasePattern):
                __tablename__ = "bad_field_groups_list_values"

                class Pattern:
                    entity = "bad_field_groups_list_values"
                    field_groups = {"basic": "not a list"}  # noqa: RUF012

    def test_field_groups_validates_string_field_names(self) -> None:
        """Field names in field_groups must be strings."""
        with pytest.raises(ValueError, match="must be strings"):

            class BadFieldGroupsStrings(BasePattern):
                __tablename__ = "bad_field_groups_strings"

                class Pattern:
                    entity = "bad_field_groups_strings"
                    field_groups = {"basic": [123, 456]}  # noqa: RUF012

    def test_role_permissions_references_valid_groups(self) -> None:
        """role_permissions must reference existing field_groups."""
        with pytest.raises(ValueError, match="unknown field_group"):

            class BadRolePermsRef(BasePattern):
                __tablename__ = "bad_role_perms_ref"

                class Pattern:
                    entity = "bad_role_perms_ref"
                    field_groups = {"basic": ["name"]}  # noqa: RUF012
                    role_permissions = {"editor": ["nonexistent"]}  # noqa: RUF012

    def test_role_permissions_validates_structure(self) -> None:
        """role_permissions must be dict[str, list[str]]."""
        with pytest.raises(ValueError):

            class BadRolePermsStructure(BasePattern):
                __tablename__ = "bad_role_perms_structure"

                class Pattern:
                    entity = "bad_role_perms_structure"
                    role_permissions = "not a dict"

    def test_role_permissions_values_must_be_lists(self) -> None:
        """role_permissions values must be lists."""
        with pytest.raises(ValueError, match="must be a list"):

            class BadRolePermsValues(BasePattern):
                __tablename__ = "bad_role_perms_values"

                class Pattern:
                    entity = "bad_role_perms_values"
                    field_groups = {"basic": ["name"]}  # noqa: RUF012
                    role_permissions = {"editor": "basic"}  # noqa: RUF012  # Should be list


class TestCompleteModelWithSyncAndRBAC:
    """Test complete model definition with all new features."""

    def test_complete_model_with_sync_and_rbac(self) -> None:
        """Full model definition with all new features."""

        class Contact(BasePattern):
            __tablename__ = "test_contacts_complete"

            class Pattern:
                entity = "contact"
                local_first = True
                field_groups: ClassVar[dict[str, list[str]]] = {
                    "basic": ["first_name", "last_name"],
                    "financial": ["credit_limit"],
                }
                role_permissions: ClassVar[dict[str, list[str]]] = {
                    "viewer": [],
                    "editor": ["basic"],
                    "owner": ["basic", "financial"],
                }

            first_name = Field(str, required=True)
            last_name = Field(str, required=True)
            credit_limit = Field(Decimal, owner_only=True)
            local_notes = Field(str, sync_exclude=True)

        # Verify Pattern config
        assert Contact.Pattern.local_first is True
        assert "basic" in Contact.Pattern.field_groups
        assert "financial" in Contact.Pattern.field_groups
        assert Contact.Pattern.role_permissions["viewer"] == []
        assert Contact.Pattern.role_permissions["editor"] == ["basic"]
        assert Contact.Pattern.role_permissions["owner"] == ["basic", "financial"]

        # Verify Field metadata in columns
        assert (
            Contact.__table__.columns["local_notes"].info["sync"]["exclude"] is True
        )
        assert (
            Contact.__table__.columns["credit_limit"].info["rbac"]["owner_only"]
            is True
        )

    def test_model_with_only_sync_config(self) -> None:
        """Model with only sync configuration (no RBAC)."""

        class SimpleSync(BasePattern):
            __tablename__ = "test_simple_sync"

            class Pattern:
                entity = "simple_sync"
                local_first = True

            name = Field(str, required=True)
            notes = Field(str, sync_exclude=True)

        assert SimpleSync.Pattern.local_first is True
        assert SimpleSync.__table__.columns["notes"].info["sync"]["exclude"] is True

    def test_model_with_only_rbac_config(self) -> None:
        """Model with only RBAC configuration (no sync)."""

        class SimpleRBAC(BasePattern):
            __tablename__ = "test_simple_rbac"

            class Pattern:
                entity = "simple_rbac"
                field_groups: ClassVar[dict[str, list[str]]] = {
                    "basic": ["name"],
                    "sensitive": ["ssn"],
                }
                role_permissions: ClassVar[dict[str, list[str]]] = {
                    "viewer": [],
                    "owner": ["basic", "sensitive"],
                }

            name = Field(str, required=True)
            ssn = Field(str, owner_only=True)

        assert "basic" in SimpleRBAC.Pattern.field_groups
        assert SimpleRBAC.__table__.columns["ssn"].info["rbac"]["owner_only"] is True

    def test_model_without_sync_or_rbac(self) -> None:
        """Model without any sync/RBAC config (backward compatible)."""

        class Legacy(BasePattern):
            __tablename__ = "test_legacy"

            class Pattern:
                entity = "legacy"

            name = Field(str, required=True)

        # Should work without errors
        assert Legacy.Pattern.entity == "legacy"
        # No sync/RBAC metadata
        assert "sync" not in Legacy.__table__.columns["name"].info
        assert "rbac" not in Legacy.__table__.columns["name"].info


class TestFieldGroupsFieldValidation:
    """Test that field_groups references are validated against actual fields."""

    def test_unknown_field_in_field_groups_logs_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Unknown fields in field_groups should log a warning."""

        class WithWarning(BasePattern):
            __tablename__ = "test_field_groups_warning"

            class Pattern:
                entity = "with_warning"
                field_groups: ClassVar[dict[str, list[str]]] = {
                    "basic": ["name", "nonexistent_field"],
                }

            name = Field(str, required=True)

        # Should log warning about unknown field
        assert any(
            "unknown field 'nonexistent_field'" in record.message
            for record in caplog.records
        )

    def test_valid_field_groups_no_warning(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """Valid field_groups should not log warnings."""
        caplog.clear()

        class NoWarning(BasePattern):
            __tablename__ = "test_field_groups_no_warning"

            class Pattern:
                entity = "no_warning"
                field_groups: ClassVar[dict[str, list[str]]] = {
                    "basic": ["name", "email"],
                }

            name = Field(str, required=True)
            email = Field(str, required=True)

        # Should not log any warnings about field_groups
        assert not any(
            "unknown field" in record.message for record in caplog.records
        )
