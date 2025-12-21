"""Tests for GatedEventBus.

Tests the priority-ordered gate chain for event interception.
"""

from dataclasses import dataclass, field
from typing import Any
from unittest.mock import Mock

import pytest

from pattern_stack.atoms.shared.events import (
    Event,
    Gate,
    GateBlocked,
    GatedEventBus,
    GateResult,
)
from pattern_stack.atoms.shared.events.gates import (
    BlocklistGate,
    EventTypeGate,
    RateLimitGate,
    ValidationGate,
)

# Sample Events for Testing


@dataclass(frozen=True)
class SampleEvent(Event):
    """Sample event for testing."""

    message: str = ""
    data: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:
        return "test.event"


@dataclass(frozen=True)
class OrderEvent(Event):
    """Order event for testing."""

    order_id: str = ""
    total: float = 0.0
    user_id: str = ""

    @property
    def event_type(self) -> str:
        return "order.created"


@dataclass(frozen=True)
class ToolCallIntent(Event):
    """Tool call intent for agent testing."""

    tool_name: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)

    @property
    def event_type(self) -> str:
        return "tool.call.intent"


# Test Gates


class AllowAllGate(Gate):
    """Gate that allows all events."""

    @property
    def name(self) -> str:
        return "allow_all"

    def check(self, event: Event) -> GateResult:
        return GateResult.ALLOW


class BlockAllGate(Gate):
    """Gate that blocks all events."""

    @property
    def name(self) -> str:
        return "block_all"

    def check(self, event: Event) -> GateResult:
        return GateResult.BLOCK

    def get_block_reason(self, event: Event) -> str:
        return "All events are blocked"


class AsyncAllowGate(Gate):
    """Async gate that allows all events."""

    @property
    def name(self) -> str:
        return "async_allow"

    async def check(self, event: Event) -> GateResult:
        return GateResult.ALLOW


class AsyncBlockGate(Gate):
    """Async gate that blocks all events."""

    @property
    def name(self) -> str:
        return "async_block"

    async def check(self, event: Event) -> GateResult:
        return GateResult.BLOCK


class ModifyingGate(Gate):
    """Gate that modifies events."""

    def __init__(self, new_message: str):
        self._new_message = new_message

    @property
    def name(self) -> str:
        return "modifying"

    def check(self, event: Event) -> Event:
        if isinstance(event, SampleEvent):
            return SampleEvent(message=self._new_message, data=event.data)
        return event


class SelectiveGate(Gate):
    """Gate that only matches specific event types."""

    def __init__(self, event_type: str, should_block: bool = False):
        self._event_type = event_type
        self._should_block = should_block

    @property
    def name(self) -> str:
        return f"selective_{self._event_type}"

    def matches(self, event: Event) -> bool:
        return event.event_type == self._event_type

    def check(self, event: Event) -> GateResult:
        if self._should_block:
            return GateResult.BLOCK
        return GateResult.ALLOW


class TrackingGate(Gate):
    """Gate that tracks check calls for testing."""

    def __init__(self, name: str = "tracking"):
        self._name = name
        self.calls: list[Event] = []

    @property
    def name(self) -> str:
        return self._name

    def check(self, event: Event) -> GateResult:
        self.calls.append(event)
        return GateResult.ALLOW


# Tests


class TestGateResult:
    """Test GateResult enum."""

    def test_allow_value(self) -> None:
        assert GateResult.ALLOW.value == "allow"

    def test_block_value(self) -> None:
        assert GateResult.BLOCK.value == "block"


class TestGateBlocked:
    """Test GateBlocked event."""

    def test_gate_blocked_attributes(self) -> None:
        original = SampleEvent(message="test")
        blocked = GateBlocked(
            original_event=original,
            gate_name="test_gate",
            reason="Test reason",
        )

        assert blocked.original_event is original
        assert blocked.gate_name == "test_gate"
        assert blocked.reason == "Test reason"
        assert blocked.event_type == "gate.blocked"


class TestGatedEventBus:
    """Test GatedEventBus class."""

    @pytest.fixture
    def bus(self) -> GatedEventBus:
        """Create fresh gated event bus for each test."""
        return GatedEventBus()

    def test_inherits_from_event_bus(self, bus: GatedEventBus) -> None:
        """Test GatedEventBus inherits EventBus functionality."""
        handler = Mock()
        bus.subscribe("test.event", handler)
        assert bus.get_handler_count("test.event") == 1

    def test_add_gate(self, bus: GatedEventBus) -> None:
        """Test adding gates."""
        gate = AllowAllGate()
        bus.add_gate(gate, priority=50)

        assert bus.get_gate_count() == 1
        assert gate in bus.gates

    def test_gates_sorted_by_priority(self, bus: GatedEventBus) -> None:
        """Test gates are sorted by priority (highest first)."""
        gate1 = AllowAllGate()
        gate2 = BlockAllGate()
        gate3 = AsyncAllowGate()

        bus.add_gate(gate1, priority=10)
        bus.add_gate(gate2, priority=100)
        bus.add_gate(gate3, priority=50)

        gates = bus.gates
        assert gates[0] is gate2  # priority 100
        assert gates[1] is gate3  # priority 50
        assert gates[2] is gate1  # priority 10

    def test_remove_gate_by_reference(self, bus: GatedEventBus) -> None:
        """Test removing gate by reference."""
        gate = AllowAllGate()
        bus.add_gate(gate)
        assert bus.get_gate_count() == 1

        result = bus.remove_gate(gate)
        assert result is True
        assert bus.get_gate_count() == 0

    def test_remove_gate_not_found(self, bus: GatedEventBus) -> None:
        """Test removing gate that doesn't exist."""
        gate1 = AllowAllGate()
        gate2 = BlockAllGate()
        bus.add_gate(gate1)

        result = bus.remove_gate(gate2)
        assert result is False
        assert bus.get_gate_count() == 1

    def test_remove_gate_by_name(self, bus: GatedEventBus) -> None:
        """Test removing gate by name."""
        gate = AllowAllGate()
        bus.add_gate(gate)
        assert bus.get_gate_count() == 1

        result = bus.remove_gate_by_name("allow_all")
        assert result is True
        assert bus.get_gate_count() == 0

    def test_remove_gate_by_name_not_found(self, bus: GatedEventBus) -> None:
        """Test removing gate by name that doesn't exist."""
        gate = AllowAllGate()
        bus.add_gate(gate)

        result = bus.remove_gate_by_name("nonexistent")
        assert result is False
        assert bus.get_gate_count() == 1

    def test_clear_gates(self, bus: GatedEventBus) -> None:
        """Test clearing all gates."""
        bus.add_gate(AllowAllGate())
        bus.add_gate(BlockAllGate())
        assert bus.get_gate_count() == 2

        bus.clear_gates()
        assert bus.get_gate_count() == 0

    def test_get_gate_by_name(self, bus: GatedEventBus) -> None:
        """Test getting gate by name."""
        gate = AllowAllGate()
        bus.add_gate(gate)

        found = bus.get_gate_by_name("allow_all")
        assert found is gate

        not_found = bus.get_gate_by_name("nonexistent")
        assert not_found is None

    def test_clear_clears_gates_too(self, bus: GatedEventBus) -> None:
        """Test that clear() clears gates along with handlers."""
        bus.add_gate(AllowAllGate())
        bus.subscribe("test.event", Mock())
        bus.add_middleware(Mock(return_value=None))

        bus.clear()

        assert bus.get_gate_count() == 0
        assert bus.get_handler_count() == 0

    async def test_publish_with_no_gates(self, bus: GatedEventBus) -> None:
        """Test publishing without any gates."""
        handler = Mock(return_value="result")
        bus.subscribe("test.event", handler)

        event = SampleEvent(message="test")
        results = await bus.publish(event)

        assert results == ["result"]
        handler.assert_called_once_with(event)

    async def test_publish_with_allow_gate(self, bus: GatedEventBus) -> None:
        """Test publishing with gate that allows."""
        handler = Mock(return_value="result")
        bus.add_gate(AllowAllGate())
        bus.subscribe("test.event", handler)

        event = SampleEvent(message="test")
        results = await bus.publish(event)

        assert results == ["result"]
        handler.assert_called_once_with(event)

    async def test_publish_with_block_gate(self, bus: GatedEventBus) -> None:
        """Test publishing with gate that blocks."""
        handler = Mock(return_value="result")
        blocked_handler = Mock()
        bus.add_gate(BlockAllGate())
        bus.subscribe("test.event", handler)
        bus.subscribe("gate.blocked", blocked_handler)

        event = SampleEvent(message="test")
        results = await bus.publish(event)

        assert results == []
        handler.assert_not_called()
        blocked_handler.assert_called_once()

        # Verify GateBlocked event
        blocked_event = blocked_handler.call_args[0][0]
        assert isinstance(blocked_event, GateBlocked)
        assert blocked_event.original_event is event
        assert blocked_event.gate_name == "block_all"
        assert blocked_event.reason == "All events are blocked"

    async def test_publish_with_async_gate(self, bus: GatedEventBus) -> None:
        """Test publishing with async gate."""
        handler = Mock(return_value="result")
        bus.add_gate(AsyncAllowGate())
        bus.subscribe("test.event", handler)

        event = SampleEvent(message="test")
        results = await bus.publish(event)

        assert results == ["result"]
        handler.assert_called_once_with(event)

    async def test_publish_with_async_block_gate(self, bus: GatedEventBus) -> None:
        """Test publishing with async gate that blocks."""
        handler = Mock(return_value="result")
        bus.add_gate(AsyncBlockGate())
        bus.subscribe("test.event", handler)

        event = SampleEvent(message="test")
        results = await bus.publish(event)

        assert results == []
        handler.assert_not_called()

    async def test_publish_with_modifying_gate(self, bus: GatedEventBus) -> None:
        """Test publishing with gate that modifies events."""
        handler = Mock(return_value="result")
        bus.add_gate(ModifyingGate("modified"))
        bus.subscribe("test.event", handler)

        event = SampleEvent(message="original")
        results = await bus.publish(event)

        assert results == ["result"]
        called_event = handler.call_args[0][0]
        assert isinstance(called_event, SampleEvent)
        assert called_event.message == "modified"

    async def test_gates_execute_in_priority_order(self, bus: GatedEventBus) -> None:
        """Test gates execute in priority order."""
        tracker1 = TrackingGate("tracker_low")
        tracker2 = TrackingGate("tracker_high")
        tracker3 = TrackingGate("tracker_mid")

        bus.add_gate(tracker1, priority=10)
        bus.add_gate(tracker2, priority=100)
        bus.add_gate(tracker3, priority=50)

        event = SampleEvent(message="test")
        await bus.publish(event)

        # All gates should have been called
        assert len(tracker1.calls) == 1
        assert len(tracker2.calls) == 1
        assert len(tracker3.calls) == 1

    async def test_blocking_gate_stops_chain(self, bus: GatedEventBus) -> None:
        """Test that blocking gate stops the chain."""
        tracker_before = TrackingGate("before")
        tracker_after = TrackingGate("after")

        bus.add_gate(tracker_before, priority=100)
        bus.add_gate(BlockAllGate(), priority=50)
        bus.add_gate(tracker_after, priority=10)

        event = SampleEvent(message="test")
        await bus.publish(event)

        # Only gate before block should have been called
        assert len(tracker_before.calls) == 1
        assert len(tracker_after.calls) == 0

    async def test_gate_matching(self, bus: GatedEventBus) -> None:
        """Test gate matches() filtering."""
        test_gate = SelectiveGate("test.event", should_block=True)
        order_gate = SelectiveGate("order.created", should_block=False)

        bus.add_gate(test_gate)
        bus.add_gate(order_gate)

        handler = Mock(return_value="result")
        bus.subscribe("test.event", handler)
        bus.subscribe("order.created", handler)

        # test.event should be blocked
        test_event = SampleEvent(message="test")
        results = await bus.publish(test_event)
        assert results == []

        # order.created should pass
        order_event = OrderEvent(order_id="123", total=100.0)
        results = await bus.publish(order_event)
        assert results == ["result"]

    async def test_modified_event_passed_to_next_gate(self, bus: GatedEventBus) -> None:
        """Test modified events are passed to subsequent gates."""
        modifier = ModifyingGate("step1")
        tracker = TrackingGate("tracker")

        bus.add_gate(modifier, priority=100)
        bus.add_gate(tracker, priority=50)

        event = SampleEvent(message="original")
        await bus.publish(event)

        # Tracker should receive modified event
        assert len(tracker.calls) == 1
        tracked = tracker.calls[0]
        assert isinstance(tracked, SampleEvent)
        assert tracked.message == "step1"


class TestEventTypeGate:
    """Test EventTypeGate class."""

    def test_exact_match(self) -> None:
        gate = EventTypeGate("test", "test.event")
        event = SampleEvent(message="test")

        assert gate.matches(event) is True

    def test_exact_no_match(self) -> None:
        gate = EventTypeGate("test", "order.created")
        event = SampleEvent(message="test")

        assert gate.matches(event) is False

    def test_prefix_match(self) -> None:
        gate = EventTypeGate("test", "test.*")
        event = SampleEvent(message="test")

        assert gate.matches(event) is True

    def test_prefix_no_match(self) -> None:
        gate = EventTypeGate("test", "order.*")
        event = SampleEvent(message="test")

        assert gate.matches(event) is False

    def test_suffix_match(self) -> None:
        gate = EventTypeGate("test", "*.intent")
        intent = ToolCallIntent(tool_name="read")

        assert gate.matches(intent) is True

    def test_suffix_no_match(self) -> None:
        gate = EventTypeGate("test", "*.intent")
        event = SampleEvent(message="test")

        assert gate.matches(event) is False

    def test_default_check_allows(self) -> None:
        gate = EventTypeGate("test", "test.event")
        event = SampleEvent(message="test")

        result = gate.check(event)
        assert result == GateResult.ALLOW


class TestBlocklistGate:
    """Test BlocklistGate class."""

    def test_blocks_listed_values(self) -> None:
        gate = BlocklistGate({"bash", "exec"}, attr="tool_name")
        event = ToolCallIntent(tool_name="bash")

        result = gate.check(event)
        assert result == GateResult.BLOCK

    def test_allows_unlisted_values(self) -> None:
        gate = BlocklistGate({"bash", "exec"}, attr="tool_name")
        event = ToolCallIntent(tool_name="read")

        result = gate.check(event)
        assert result == GateResult.ALLOW

    def test_allows_missing_attribute(self) -> None:
        gate = BlocklistGate({"bash", "exec"}, attr="tool_name")
        event = SampleEvent(message="test")  # No tool_name attribute

        result = gate.check(event)
        assert result == GateResult.ALLOW

    def test_block_reason(self) -> None:
        gate = BlocklistGate({"bash"}, attr="tool_name")
        event = ToolCallIntent(tool_name="bash")

        reason = gate.get_block_reason(event)
        assert "tool_name" in reason
        assert "bash" in reason

    def test_custom_name(self) -> None:
        gate = BlocklistGate({"bash"}, name="dangerous_tools")
        assert gate.name == "dangerous_tools"


class TestValidationGate:
    """Test ValidationGate class."""

    def test_allows_valid_event(self) -> None:
        gate = ValidationGate(
            "positive_total",
            validator=lambda e: getattr(e, "total", 0) > 0,
        )
        event = OrderEvent(order_id="123", total=100.0)

        result = gate.check(event)
        assert result == GateResult.ALLOW

    def test_blocks_invalid_event(self) -> None:
        gate = ValidationGate(
            "positive_total",
            validator=lambda e: getattr(e, "total", 0) > 0,
        )
        event = OrderEvent(order_id="123", total=0.0)

        result = gate.check(event)
        assert result == GateResult.BLOCK

    def test_custom_error_message(self) -> None:
        gate = ValidationGate(
            "positive_total",
            validator=lambda e: getattr(e, "total", 0) > 0,
            error_message="Order total must be positive",
        )
        event = OrderEvent(order_id="123", total=0.0)

        reason = gate.get_block_reason(event)
        assert reason == "Order total must be positive"


class TestRateLimitGate:
    """Test RateLimitGate class."""

    @pytest.fixture
    def gate(self) -> RateLimitGate:
        return RateLimitGate(
            key_fn=lambda e: getattr(e, "user_id", "default"),
            limit=3,
            window_seconds=60,
        )

    async def test_allows_under_limit(self, gate: RateLimitGate) -> None:
        event = OrderEvent(order_id="1", total=100.0, user_id="user1")

        # First 3 should pass
        for _ in range(3):
            result = await gate.check(event)
            assert result == GateResult.ALLOW

    async def test_blocks_over_limit(self, gate: RateLimitGate) -> None:
        event = OrderEvent(order_id="1", total=100.0, user_id="user1")

        # Use up limit
        for _ in range(3):
            await gate.check(event)

        # 4th should be blocked
        result = await gate.check(event)
        assert result == GateResult.BLOCK

    async def test_different_keys_independent(self, gate: RateLimitGate) -> None:
        event1 = OrderEvent(order_id="1", total=100.0, user_id="user1")
        event2 = OrderEvent(order_id="2", total=100.0, user_id="user2")

        # Use up user1's limit
        for _ in range(3):
            await gate.check(event1)

        # user2 should still be allowed
        result = await gate.check(event2)
        assert result == GateResult.ALLOW

    def test_get_remaining(self, gate: RateLimitGate) -> None:
        assert gate.get_remaining("user1") == 3

    async def test_get_remaining_after_calls(self, gate: RateLimitGate) -> None:
        event = OrderEvent(order_id="1", total=100.0, user_id="user1")
        await gate.check(event)
        await gate.check(event)

        assert gate.get_remaining("user1") == 1

    def test_reset_specific_key(self, gate: RateLimitGate) -> None:
        gate._calls["user1"] = [1.0, 2.0]
        gate._calls["user2"] = [1.0]

        gate.reset("user1")

        assert "user1" not in gate._calls
        assert "user2" in gate._calls

    def test_reset_all(self, gate: RateLimitGate) -> None:
        gate._calls["user1"] = [1.0, 2.0]
        gate._calls["user2"] = [1.0]

        gate.reset()

        assert len(gate._calls) == 0

    async def test_block_reason(self, gate: RateLimitGate) -> None:
        event = OrderEvent(order_id="1", total=100.0, user_id="user1")

        reason = gate.get_block_reason(event)
        assert "user1" in reason
        assert "3" in reason  # limit
        assert "60" in reason  # window

    def test_get_tracked_key_count(self, gate: RateLimitGate) -> None:
        """Test tracking key count for monitoring."""
        assert gate.get_tracked_key_count() == 0

        gate._calls["user1"] = [1.0]
        gate._calls["user2"] = [2.0]
        assert gate.get_tracked_key_count() == 2

    def test_cleanup_removes_inactive_keys(self, gate: RateLimitGate) -> None:
        """Test cleanup removes keys with expired timestamps."""
        now = 1000.0
        old_time = now - gate._window - 1  # Outside window

        # Add some old entries
        gate._calls["old_user"] = [old_time]
        gate._calls["empty_user"] = []

        # Add a current entry (mock time by adding recent timestamp)
        gate._calls["active_user"] = [now]

        # Monkey-patch time for test
        import pattern_stack.atoms.shared.events.gates.rate_limit as rl_module

        original_time = rl_module.time
        rl_module.time = lambda: now

        try:
            removed = gate.cleanup()

            assert removed == 2  # old_user and empty_user
            assert "old_user" not in gate._calls
            assert "empty_user" not in gate._calls
            assert "active_user" in gate._calls
        finally:
            rl_module.time = original_time

    def test_cleanup_returns_count(self, gate: RateLimitGate) -> None:
        """Test cleanup returns number of removed keys."""
        # No keys to clean
        assert gate.cleanup() == 0

        # Add expired key
        gate._calls["expired"] = [0.0]  # Very old timestamp
        removed = gate.cleanup()
        assert removed == 1


class TestGatedEventBusWithMiddleware:
    """Test GatedEventBus interaction with middleware."""

    @pytest.fixture
    def bus(self) -> GatedEventBus:
        return GatedEventBus()

    async def test_gates_run_before_middleware(self, bus: GatedEventBus) -> None:
        """Test gates run before middleware."""
        order = []

        def middleware(event: Event) -> Event:
            order.append("middleware")
            return event

        class OrderTrackingGate(Gate):
            @property
            def name(self) -> str:
                return "order_tracking"

            def check(self, event: Event) -> GateResult:
                order.append("gate")
                return GateResult.ALLOW

        bus.add_gate(OrderTrackingGate())
        bus.add_middleware(middleware)
        bus.subscribe("test.event", lambda e: order.append("handler"))

        await bus.publish(SampleEvent(message="test"))

        assert order == ["gate", "middleware", "handler"]

    async def test_blocked_event_skips_middleware(self, bus: GatedEventBus) -> None:
        """Test blocked events don't go through middleware."""
        middleware_called = []

        def middleware(event: Event) -> Event:
            middleware_called.append(event)
            return event

        bus.add_gate(BlockAllGate())
        bus.add_middleware(middleware)

        await bus.publish(SampleEvent(message="test"))

        # Only GateBlocked event should go through middleware
        assert len(middleware_called) == 1
        assert isinstance(middleware_called[0], GateBlocked)


class TestIntegrationScenarios:
    """Integration tests for real-world scenarios."""

    async def test_agent_tool_approval_flow(self) -> None:
        """Test agent-style tool approval with dangerous tool blocking."""
        bus = GatedEventBus()

        # Block dangerous tools
        bus.add_gate(
            BlocklistGate(
                {"bash", "exec", "rm"},
                attr="tool_name",
                name="dangerous_tools",
            ),
            priority=100,
        )

        # Track approved and blocked
        approved: list[Event] = []
        blocked: list[GateBlocked] = []

        bus.subscribe("tool.call.intent", lambda e: approved.append(e))
        bus.subscribe("gate.blocked", lambda e: blocked.append(e))

        # Safe tool should pass
        await bus.publish(ToolCallIntent(tool_name="read", arguments={}))
        assert len(approved) == 1
        assert len(blocked) == 0

        # Dangerous tool should be blocked
        await bus.publish(ToolCallIntent(tool_name="bash", arguments={}))
        assert len(approved) == 1  # No change
        assert len(blocked) == 1
        assert blocked[0].gate_name == "dangerous_tools"

    async def test_order_validation_pipeline(self) -> None:
        """Test order processing with validation and rate limiting.

        Note: Rate limit gate runs first (priority 80), so it counts events
        even if validation (priority 40) later blocks them. This is correct
        behavior - you can't circumvent rate limits with invalid requests.
        """
        bus = GatedEventBus()

        # Rate limit per user - limit of 3 to demonstrate both gates
        bus.add_gate(
            RateLimitGate(
                key_fn=lambda e: getattr(e, "user_id", ""),
                limit=3,
                window_seconds=60,
            ),
            priority=80,
        )

        # Validate positive total
        bus.add_gate(
            ValidationGate(
                name="positive_total",
                validator=lambda e: getattr(e, "total", 0) > 0,
                error_message="Order total must be positive",
            ),
            priority=40,
        )

        processed: list[Event] = []
        blocked: list[GateBlocked] = []

        bus.subscribe("order.created", lambda e: processed.append(e))
        bus.subscribe("gate.blocked", lambda e: blocked.append(e))

        # Valid order should pass (rate limit count=1)
        await bus.publish(OrderEvent(order_id="1", total=100.0, user_id="user1"))
        assert len(processed) == 1

        # Invalid total should be blocked by validation (rate limit count=2)
        await bus.publish(OrderEvent(order_id="2", total=0.0, user_id="user1"))
        assert len(processed) == 1
        assert len(blocked) == 1
        assert blocked[0].gate_name == "positive_total"

        # Third valid order passes (rate limit count=3)
        await bus.publish(OrderEvent(order_id="3", total=50.0, user_id="user1"))
        assert len(processed) == 2

        # Fourth order should be rate limited (count=3, limit=3)
        await bus.publish(OrderEvent(order_id="4", total=50.0, user_id="user1"))
        assert len(processed) == 2  # Rate limited
        assert len(blocked) == 2
        assert blocked[1].gate_name == "rate_limit"

    async def test_multi_gate_modification_chain(self) -> None:
        """Test event modification through multiple gates."""
        bus = GatedEventBus()

        class PrefixGate(Gate):
            @property
            def name(self) -> str:
                return "prefix"

            def check(self, event: Event) -> Event:
                if isinstance(event, SampleEvent):
                    return SampleEvent(
                        message=f"[PREFIX] {event.message}",
                        data=event.data,
                    )
                return event

        class SuffixGate(Gate):
            @property
            def name(self) -> str:
                return "suffix"

            def check(self, event: Event) -> Event:
                if isinstance(event, SampleEvent):
                    return SampleEvent(
                        message=f"{event.message} [SUFFIX]",
                        data=event.data,
                    )
                return event

        bus.add_gate(PrefixGate(), priority=100)
        bus.add_gate(SuffixGate(), priority=50)

        received: list[SampleEvent] = []
        bus.subscribe("test.event", lambda e: received.append(e))

        await bus.publish(SampleEvent(message="Hello"))

        assert len(received) == 1
        assert received[0].message == "[PREFIX] Hello [SUFFIX]"
