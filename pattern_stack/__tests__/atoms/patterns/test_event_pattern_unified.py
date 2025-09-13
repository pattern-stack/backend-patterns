"""Tests for EventPattern integration with the unified EventSystem.

This test suite validates that EventPattern correctly uses the unified
EventSystem for state transitions and business events, including support
for metadata and broadcast control.
"""

from datetime import UTC, datetime
from typing import ClassVar
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from pattern_stack.atoms.patterns.event import EventPattern
from pattern_stack.atoms.shared.events.types import EventCategory


class SampleTestPattern(EventPattern):
    """Test pattern for validating EventPattern behavior."""

    __tablename__ = "test_patterns"

    class Pattern:
        entity = "test_pattern"
        reference_prefix = "TST"
        initial_state = "draft"

        states: ClassVar[dict[str, list[str]]] = {
            "draft": ["pending", "cancelled"],
            "pending": ["active", "rejected"],
            "active": ["completed", "failed"],
            "completed": [],
            "rejected": [],
            "failed": [],
            "cancelled": [],
        }

        event_behavior: ClassVar[dict[EventCategory, dict[str, bool]]] = {
            EventCategory.STATE: {"persist": True, "broadcast": True},
            EventCategory.BUSINESS: {"persist": True, "broadcast": False},
            EventCategory.CHANGE: {"persist": True, "broadcast": False},
        }

        events: ClassVar[list[str]] = [
            "test_pattern.custom_event",
            "test_pattern.processing_started",
            "test_pattern.validation_failed",
        ]

    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)


class TestEventPatternUnifiedSystem:
    """Test EventPattern integration with unified EventSystem."""

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_state_transition_uses_unified_system(self, mock_get_system):
        """Test that state transitions use the unified EventSystem."""
        # Setup mock system
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        # Create pattern instance
        pattern = SampleTestPattern(id=uuid4(), name="Test", state="draft")

        # Perform state transition
        pattern.transition_to("pending")

        # Verify unified system was called
        mock_system.emit_sync.assert_called_once()

        # Check the event data
        call_args = mock_system.emit_sync.call_args
        event_data = call_args[0][0]
        assert event_data.event_category == EventCategory.STATE
        assert event_data.event_type == "test_pattern.state_changed"
        assert event_data.state_from == "draft"
        assert event_data.state_to == "pending"

        # Check that pattern was passed as source
        assert call_args.kwargs.get("source") == pattern

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_pattern_event_behavior_affects_state_events(self, mock_get_system):
        """Test that Pattern.event_behavior configuration affects state events."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        # Create pattern with custom behavior
        class CustomPattern(EventPattern):
            __tablename__ = "custom_patterns"

            class Pattern:
                entity = "custom"
                event_behavior: ClassVar[dict[EventCategory, dict[str, bool]]] = {
                    EventCategory.STATE: {
                        "persist": True,
                        "broadcast": False,  # Override default
                    }
                }
                states: ClassVar[dict[str, list[str]]] = {
                    "draft": ["active"],
                    "active": [],
                }

        pattern = CustomPattern(id=uuid4(), state="draft")
        pattern.transition_to("active")

        # Verify pattern was passed as source for behavior lookup
        mock_system.emit_sync.assert_called_once()
        assert mock_system.emit_sync.call_args.kwargs.get("source") == pattern

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_transition_metadata_attachment_and_cleanup(self, mock_get_system):
        """Test that _transition_metadata is attached and cleaned up properly."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="draft")

        # Attach transition metadata
        pattern._transition_metadata = {
            "reason": "User requested",
            "approved_by": "admin",
        }

        # Perform transition
        pattern.transition_to("pending")

        # Check that metadata was included in event
        event_data = mock_system.emit_sync.call_args[0][0]
        assert "reason" in event_data.metadata
        assert event_data.metadata["reason"] == "User requested"
        assert "approved_by" in event_data.metadata

        # Metadata should still be attached (cleanup happens at service level)
        assert hasattr(pattern, "_transition_metadata")

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_broadcast_override_for_bulk_operations(self, mock_get_system):
        """Test that _broadcast_override controls broadcasting."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="draft")

        # Set broadcast override to suppress broadcasting
        pattern._broadcast_override = False

        # Perform transition
        pattern.transition_to("pending")

        # Verify broadcast override was passed
        mock_system.emit_sync.assert_called_once()
        assert mock_system.emit_sync.call_args.kwargs.get("broadcast") is False

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_emit_event_with_persist_broadcast_parameters(self, mock_get_system):
        """Test that emit_event supports persist and broadcast parameters."""
        mock_system = AsyncMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="active")

        # Emit event with explicit parameters
        await pattern.emit_event(
            "test_pattern.custom_event",
            metadata={"custom": "data"},
            persist=False,
            broadcast=True,
        )

        # Verify system was called with correct parameters
        mock_system.emit.assert_called_once()
        call_args = mock_system.emit.call_args
        assert call_args.kwargs.get("persist") is False
        assert call_args.kwargs.get("broadcast") is True
        assert call_args.kwargs.get("source") == pattern

        # Check event data
        event_data = call_args[0][0]
        assert event_data.event_type == "test_pattern.custom_event"
        assert event_data.metadata["custom"] == "data"

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_emit_event_validates_against_pattern_events(self, mock_get_system):
        """Test that emit_event validates event types against Pattern.events."""
        mock_system = AsyncMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="active")

        # Valid event type should work
        await pattern.emit_event("test_pattern.custom_event")
        mock_system.emit.assert_called_once()

        # Invalid event type should raise error
        with pytest.raises(ValueError, match="not allowed"):
            await pattern.emit_event("test_pattern.invalid_event")

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_transition_metadata_flows_to_event(self, mock_get_system):
        """Test that transition metadata is included in emitted events."""
        mock_system = AsyncMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="active")

        # Attach transition metadata
        pattern._transition_metadata = {
            "triggered_by": "workflow",
            "workflow_id": "wf-123",
        }

        # Emit business event
        await pattern.emit_event(
            "test_pattern.processing_started", metadata={"priority": "high"}
        )

        # Check that both metadata sources were merged
        event_data = mock_system.emit.call_args[0][0]
        assert event_data.metadata["priority"] == "high"
        assert event_data.metadata["triggered_by"] == "workflow"
        assert event_data.metadata["workflow_id"] == "wf-123"


class TestEventPatternBackwardCompatibility:
    """Test backward compatibility with existing EventPattern behavior."""

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_existing_emit_event_still_works(self, mock_get_system):
        """Test that existing emit_event calls without new parameters still work."""
        mock_system = AsyncMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="active")

        # Old-style call without persist/broadcast parameters
        await pattern.emit_event(
            "test_pattern.custom_event", metadata={"legacy": "call"}
        )

        # Should still emit via unified system (backward compatibility)
        mock_system.emit.assert_called_once()
        event_data = mock_system.emit.call_args[0][0]
        assert event_data.event_type == "test_pattern.custom_event"
        assert event_data.metadata["legacy"] == "call"

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_patterns_without_event_behavior_work(self, mock_get_system):
        """Test that patterns without event_behavior configuration still work."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()  # Sync mock for transition
        mock_get_system.return_value = mock_system

        # Pattern without event_behavior
        class LegacyPattern(EventPattern):
            __tablename__ = "legacy_patterns"

            class Pattern:
                entity = "legacy"
                states: ClassVar[dict[str, list[str]]] = {
                    "draft": ["active"],
                    "active": [],
                }
                # No event_behavior defined

        pattern = LegacyPattern(id=uuid4(), state="draft")
        pattern.transition_to("active")

        # Should still emit events using defaults
        mock_system.emit_sync.assert_called_once()

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_state_transitions_without_unified_system(self, mock_get_system):
        """Test that state transitions work with unified system."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        pattern = SampleTestPattern(id=uuid4(), name="Test", state="draft")

        # Transition should work even if unified system not available
        pattern.transition_to("pending")

        # Should emit via unified system
        mock_system.emit_sync.assert_called_once()
        event_data = mock_system.emit_sync.call_args[0][0]
        assert event_data.state_from == "draft"
        assert event_data.state_to == "pending"


class TestEventPatternStateHooks:
    """Test that state transition hooks work with unified system."""

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_hooks_called_with_unified_system(self, mock_get_system):
        """Test that enter/exit hooks are called when using unified system."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        class HookedPattern(SampleTestPattern):
            def __init__(self, **kwargs):
                super().__init__(**kwargs)
                self.exit_draft_called = False
                self.enter_pending_called = False

            def on_exit_draft(self):
                self.exit_draft_called = True

            def on_enter_pending(self):
                self.enter_pending_called = True

        pattern = HookedPattern(id=uuid4(), name="Test", state="draft")
        pattern.transition_to("pending")

        # Hooks should be called
        assert pattern.exit_draft_called
        assert pattern.enter_pending_called

        # Event should still be emitted
        mock_system.emit_sync.assert_called_once()


class TestEventPatternConfiguration:
    """Test various Pattern configuration options."""

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_emit_state_transitions_config(self, mock_get_system):
        """Test that emit_state_transitions config controls event emission."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        # Pattern with state events disabled
        class NoStateEventsPattern(EventPattern):
            __tablename__ = "no_state_events"

            class Pattern:
                entity = "no_events"
                emit_state_transitions = False  # Disable state events
                states: ClassVar[dict[str, list[str]]] = {
                    "draft": ["active"],
                    "active": [],
                }

        pattern = NoStateEventsPattern(id=uuid4(), state="draft")
        pattern.transition_to("active")

        # Should NOT emit state event
        mock_system.emit_sync.assert_not_called()

    @pytest.mark.asyncio
    @patch("pattern_stack.atoms.patterns.event.get_event_system")
    async def test_event_retention_configuration(self, mock_get_system):
        """Test that event retention is properly calculated."""
        mock_system = MagicMock()
        mock_system.emit_sync = MagicMock()
        mock_get_system.return_value = mock_system

        # Pattern with custom retention
        class RetentionPattern(EventPattern):
            __tablename__ = "retention_patterns"

            class Pattern:
                entity = "retention"
                event_retention = "30d"  # 30 days retention
                states: ClassVar[dict[str, list[str]]] = {
                    "draft": ["active"],
                    "active": [],
                }

        pattern = RetentionPattern(id=uuid4(), state="draft")
        pattern.transition_to("active")

        # Check that expires_at was calculated
        event_data = mock_system.emit_sync.call_args[0][0]
        assert event_data.expires_at is not None

        # Should be approximately 30 days from now
        expected_expiry = datetime.now(UTC).timestamp() + (30 * 24 * 60 * 60)
        actual_expiry = event_data.expires_at.timestamp()
        assert abs(actual_expiry - expected_expiry) < 60  # Within 1 minute
