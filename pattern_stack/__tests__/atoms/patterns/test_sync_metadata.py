"""Tests for sync metadata configuration in Pattern models.

This module tests the sync metadata fields (local_first, sync_exclude) that
are used by sync-patterns to determine how entities should be synchronized.
"""

import pytest

from pattern_stack.atoms.api.openapi import get_sync_metadata
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.fields import Field


@pytest.mark.unit
class TestSyncMetadataConfiguration:
    """Tests for sync metadata in Pattern configuration."""

    def test_pattern_without_sync_metadata(self) -> None:
        """Test that patterns without sync metadata work normally."""

        class BasicPattern(BasePattern):
            """Pattern without sync configuration."""

            __tablename__ = "test_basic_patterns"

            class Pattern:
                """Pattern config without sync."""

                entity = "basic_pattern"

            name = Field(str, required=True)

        # Should work without sync metadata
        pattern = BasicPattern(name="Test")
        assert pattern.name == "Test"

        # get_sync_metadata should return None
        sync_metadata = get_sync_metadata(BasicPattern)
        assert sync_metadata is None

    def test_pattern_with_local_first_true(self) -> None:
        """Test pattern with local_first=True (optimistic mode)."""

        class OptimisticPattern(BasePattern):
            """Pattern with optimistic sync."""

            __tablename__ = "test_optimistic_patterns"

            class Pattern:
                """Pattern config with optimistic sync."""

                entity = "optimistic_pattern"
                local_first = True  # Optimistic mode

            name = Field(str, required=True)

        # Should work with local_first
        pattern = OptimisticPattern(name="Test")
        assert pattern.name == "Test"

        # get_sync_metadata should return the config
        sync_metadata = get_sync_metadata(OptimisticPattern)
        assert sync_metadata is not None
        assert sync_metadata["local_first"] is True
        assert sync_metadata["sync_exclude"] is False

    def test_pattern_with_sync_exclude_true(self) -> None:
        """Test pattern with sync_exclude=True (server-only)."""

        class ServerOnlyPattern(BasePattern):
            """Pattern that is never synced to clients."""

            __tablename__ = "test_server_only_patterns"

            class Pattern:
                """Pattern config for server-only entity."""

                entity = "server_only_pattern"
                sync_exclude = True  # Server-only

            secret_key = Field(str, required=True)

        # Should work with sync_exclude
        pattern = ServerOnlyPattern(secret_key="secret123")
        assert pattern.secret_key == "secret123"

        # get_sync_metadata should return the config
        sync_metadata = get_sync_metadata(ServerOnlyPattern)
        assert sync_metadata is not None
        assert sync_metadata["local_first"] is False
        assert sync_metadata["sync_exclude"] is True

    def test_pattern_with_both_sync_flags(self) -> None:
        """Test pattern with both local_first and sync_exclude."""

        class BothFlagsPattern(BasePattern):
            """Pattern with both sync flags set."""

            __tablename__ = "test_both_flags_patterns"

            class Pattern:
                """Pattern config with both flags."""

                entity = "both_flags_pattern"
                local_first = True
                sync_exclude = True

            name = Field(str, required=True)

        # Should work with both flags
        pattern = BothFlagsPattern(name="Test")
        assert pattern.name == "Test"

        # get_sync_metadata should return both values
        sync_metadata = get_sync_metadata(BothFlagsPattern)
        assert sync_metadata is not None
        assert sync_metadata["local_first"] is True
        assert sync_metadata["sync_exclude"] is True

    def test_pattern_with_local_first_false_explicit(self) -> None:
        """Test pattern with explicit local_first=False (confirmed mode)."""

        class ConfirmedPattern(BasePattern):
            """Pattern with confirmed sync."""

            __tablename__ = "test_confirmed_patterns"

            class Pattern:
                """Pattern config with confirmed sync."""

                entity = "confirmed_pattern"
                local_first = False  # Explicit confirmed mode

            name = Field(str, required=True)

        # Should work with explicit local_first=False
        pattern = ConfirmedPattern(name="Test")
        assert pattern.name == "Test"

        # get_sync_metadata should return None for default values
        sync_metadata = get_sync_metadata(ConfirmedPattern)
        assert sync_metadata is None  # All defaults, so None returned

    def test_invalid_local_first_type_raises_error(self) -> None:
        """Test that non-boolean local_first raises ValueError."""

        with pytest.raises(ValueError) as exc_info:

            class InvalidLocalFirstPattern(BasePattern):
                """Pattern with invalid local_first type."""

                __tablename__ = "test_invalid_local_first"

                class Pattern:
                    """Pattern config with invalid local_first."""

                    entity = "invalid_local_first"
                    local_first = "true"  # String instead of bool

                name = Field(str, required=True)

        assert "local_first must be a boolean" in str(exc_info.value)

    def test_invalid_sync_exclude_type_raises_error(self) -> None:
        """Test that non-boolean sync_exclude raises ValueError."""

        with pytest.raises(ValueError) as exc_info:

            class InvalidSyncExcludePattern(BasePattern):
                """Pattern with invalid sync_exclude type."""

                __tablename__ = "test_invalid_sync_exclude"

                class Pattern:
                    """Pattern config with invalid sync_exclude."""

                    entity = "invalid_sync_exclude"
                    sync_exclude = 1  # Integer instead of bool

                name = Field(str, required=True)

        assert "sync_exclude must be a boolean" in str(exc_info.value)

    def test_pattern_inheritance_with_sync_metadata(self) -> None:
        """Test that sync metadata is read from each class's own Pattern config."""

        class ParentPattern(BasePattern):
            """Parent pattern with sync config."""

            __tablename__ = "test_parent_patterns_inherit"

            class Pattern:
                """Parent pattern config."""

                entity = "parent_pattern"
                local_first = True

            name = Field(str, required=True)

        class ChildPattern(BasePattern):
            """Child pattern with different sync config."""

            __tablename__ = "test_child_patterns_inherit"

            class Pattern:
                """Child pattern config with different sync settings."""

                entity = "child_pattern"
                sync_exclude = True  # Different from parent

            name = Field(str, required=True)
            age = Field(int, required=True)

        # Both should work independently
        parent = ParentPattern(name="Parent")
        child = ChildPattern(name="Child", age=25)
        assert parent.name == "Parent"
        assert child.name == "Child"
        assert child.age == 25

        # Each class has its own sync metadata
        parent_metadata = get_sync_metadata(ParentPattern)
        assert parent_metadata is not None
        assert parent_metadata["local_first"] is True
        assert parent_metadata["sync_exclude"] is False

        child_metadata = get_sync_metadata(ChildPattern)
        assert child_metadata is not None
        assert child_metadata["local_first"] is False
        assert child_metadata["sync_exclude"] is True


@pytest.mark.unit
class TestGetSyncMetadata:
    """Tests for get_sync_metadata() utility function."""

    def test_get_sync_metadata_no_pattern_class(self) -> None:
        """Test get_sync_metadata with class that has no Pattern config."""

        class NoPatternClass:
            """Class without Pattern configuration."""


        result = get_sync_metadata(NoPatternClass)
        assert result is None

    def test_get_sync_metadata_with_defaults(self) -> None:
        """Test that default values (both False) return None."""

        class DefaultsPattern(BasePattern):
            """Pattern with default sync values."""

            __tablename__ = "test_defaults_pattern"

            class Pattern:
                """Pattern with defaults."""

                entity = "defaults_pattern"
                local_first = False
                sync_exclude = False

            name = Field(str, required=True)

        result = get_sync_metadata(DefaultsPattern)
        # Should return None when all values are defaults
        assert result is None

    def test_get_sync_metadata_returns_dict(self) -> None:
        """Test that get_sync_metadata returns expected dictionary structure."""

        class SyncPattern(BasePattern):
            """Pattern with sync configuration."""

            __tablename__ = "test_sync_pattern"

            class Pattern:
                """Pattern with sync."""

                entity = "sync_pattern"
                local_first = True
                sync_exclude = False

            name = Field(str, required=True)

        result = get_sync_metadata(SyncPattern)
        assert isinstance(result, dict)
        assert "local_first" in result
        assert "sync_exclude" in result
        assert result["local_first"] is True
        assert result["sync_exclude"] is False


@pytest.mark.unit
class TestSyncMetadataDocumentation:
    """Tests to verify sync metadata is properly documented."""

    def test_basepattern_docstring_mentions_sync(self) -> None:
        """Test that BasePattern docstring documents sync metadata."""
        from pattern_stack.atoms.patterns.base import BasePattern

        docstring = BasePattern.__doc__
        assert docstring is not None
        assert "Sync Metadata" in docstring or "sync" in docstring.lower()
        assert "local_first" in docstring
        assert "sync_exclude" in docstring

    def test_sync_metadata_example_in_docstring(self) -> None:
        """Test that BasePattern docstring includes sync example."""
        from pattern_stack.atoms.patterns.base import BasePattern

        docstring = BasePattern.__doc__
        assert docstring is not None
        # Should have example showing how to use sync metadata
        assert "class Pattern:" in docstring
        # Check for explanation of optimistic vs confirmed mode
        assert "optimistic" in docstring.lower() or "local_first" in docstring
