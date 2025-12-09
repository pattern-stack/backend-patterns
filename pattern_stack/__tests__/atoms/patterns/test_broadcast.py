"""Tests for BroadcastConfig."""

from typing import ClassVar

from pattern_stack.atoms.patterns import BroadcastConfig, EventPattern


class TestBroadcastConfigDefaults:
    """Tests for default values of BroadcastConfig."""

    def test_broadcast_config_defaults(self):
        """Default values are correct."""
        config = BroadcastConfig()

        assert config.channel is None
        assert config.events == []
        assert config.enabled is True


class TestBroadcastConfigCustomChannel:
    """Tests for custom channel configuration."""

    def test_broadcast_config_custom_channel(self):
        """Custom channel name works."""
        config = BroadcastConfig(channel="agent")

        assert config.channel == "agent"
        assert config.events == []
        assert config.enabled is True


class TestGetChannelName:
    """Tests for get_channel_name method."""

    def test_get_channel_name_explicit(self):
        """Returns explicit channel when set."""
        config = BroadcastConfig(channel="agent")

        assert config.get_channel_name("Conversation") == "agent"
        assert config.get_channel_name("Order") == "agent"

    def test_get_channel_name_default(self):
        """Returns lowercase pattern name when channel is None."""
        config = BroadcastConfig()

        assert config.get_channel_name("Conversation") == "conversation"
        assert config.get_channel_name("Order") == "order"
        assert config.get_channel_name("MyPattern") == "mypattern"


class TestHasEvent:
    """Tests for has_event method."""

    def test_has_event_in_list(self):
        """Returns True for events in the list."""
        config = BroadcastConfig(events=["created", "completed", "failed"])

        assert config.has_event("created") is True
        assert config.has_event("completed") is True
        assert config.has_event("failed") is True

    def test_has_event_not_in_list(self):
        """Returns False for events not in the list."""
        config = BroadcastConfig(events=["created", "completed"])

        assert config.has_event("deleted") is False
        assert config.has_event("updated") is False
        assert config.has_event("cancelled") is False

    def test_has_event_empty_list(self):
        """Returns True for any event when list is empty."""
        config = BroadcastConfig()

        assert config.has_event("anything") is True
        assert config.has_event("created") is True
        assert config.has_event("deleted") is True
        assert config.has_event("random_event") is True


class TestEnabledFlag:
    """Tests for enabled flag."""

    def test_enabled_default(self):
        """Enabled is True by default."""
        config = BroadcastConfig()

        assert config.enabled is True

    def test_disabled_config(self):
        """Can set enabled=False."""
        config = BroadcastConfig(enabled=False)

        assert config.enabled is False
        assert config.channel is None
        assert config.events == []


class TestBroadcastConfigWithPattern:
    """Tests for BroadcastConfig integration with Pattern classes."""

    def test_broadcast_config_with_pattern(self):
        """Example integration showing config on a Pattern class."""

        class Conversation(EventPattern):
            __tablename__ = "test_conversation"

            class Pattern:
                entity = "conversation"
                states: ClassVar = {"pending": ["active"], "active": ["completed"]}

                broadcast = BroadcastConfig(
                    channel="agent",
                    events=["started", "completed", "failed"],
                )

        # Verify the config is accessible on the Pattern class
        config = Conversation.Pattern.broadcast

        assert config.channel == "agent"
        assert config.events == ["started", "completed", "failed"]
        assert config.enabled is True

        # Verify get_channel_name works
        assert config.get_channel_name("Conversation") == "agent"

        # Verify has_event works
        assert config.has_event("started") is True
        assert config.has_event("completed") is True
        assert config.has_event("failed") is True
        assert config.has_event("deleted") is False

    def test_pattern_with_default_channel(self):
        """Pattern using default channel name."""

        class Order(EventPattern):
            __tablename__ = "test_order"

            class Pattern:
                entity = "order"
                states: ClassVar = {"draft": ["submitted"], "submitted": ["completed"]}

                broadcast = BroadcastConfig(
                    events=["created", "fulfilled", "cancelled"],
                )

        config = Order.Pattern.broadcast

        # Should default to lowercase pattern name
        assert config.get_channel_name("Order") == "order"
        assert config.events == ["created", "fulfilled", "cancelled"]

    def test_pattern_with_disabled_broadcasting(self):
        """Pattern with broadcasting disabled."""

        class InternalProcess(EventPattern):
            __tablename__ = "test_internal_process"

            class Pattern:
                entity = "process"
                states: ClassVar = {"pending": ["running"], "running": ["done"]}

                broadcast = BroadcastConfig(enabled=False)

        config = InternalProcess.Pattern.broadcast

        assert config.enabled is False
        # Even when disabled, other fields should still work
        assert config.get_channel_name("InternalProcess") == "internalprocess"
        # Empty events list allows all events
        assert config.has_event("anything") is True

    def test_multiple_patterns_with_different_configs(self):
        """Multiple patterns can have different broadcast configs."""

        class PatternA(EventPattern):
            __tablename__ = "test_pattern_a"

            class Pattern:
                entity = "pattern_a"
                states: ClassVar = {"pending": ["done"]}
                broadcast = BroadcastConfig(
                    channel="channel_a",
                    events=["event_a"],
                )

        class PatternB(EventPattern):
            __tablename__ = "test_pattern_b"

            class Pattern:
                entity = "pattern_b"
                states: ClassVar = {"pending": ["done"]}
                broadcast = BroadcastConfig(
                    channel="channel_b",
                    events=["event_b"],
                    enabled=False,
                )

        config_a = PatternA.Pattern.broadcast
        config_b = PatternB.Pattern.broadcast

        # Each pattern has its own independent config
        assert config_a.channel == "channel_a"
        assert config_b.channel == "channel_b"

        assert config_a.events == ["event_a"]
        assert config_b.events == ["event_b"]

        assert config_a.enabled is True
        assert config_b.enabled is False
