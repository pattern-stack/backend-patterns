"""Tests for activity tracking improvements based on PR #124 feedback.

This module tests the improvements made to address:
1. Thread safety for activity tracking setup
2. Performance optimizations with signature caching
3. Error handling and monitoring hooks
4. Async/sync context handling
5. Configuration validation
"""

import asyncio
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import ClassVar
from unittest.mock import MagicMock, patch

import pytest

from pattern_stack.atoms.patterns import (
    ActorPattern,
    add_activity_monitoring_hook,
    get_activity_metrics,
)
from pattern_stack.atoms.patterns.decorators import _get_cached_signature


class TestThreadSafety:
    """Test thread safety improvements for activity tracking setup."""

    def test_concurrent_activity_setup(self):
        """Test that concurrent activity tracking setup is thread-safe."""

        class ConcurrentActor(ActorPattern):
            __tablename__ = "test_concurrent_actors"

            class Pattern:
                entity = "concurrent_actor"
                reference_prefix = "CA"
                activity_triggers: ClassVar[list[str]] = ["action_performed"]

            def action_performed(self):
                pass

        # Track setup calls
        setup_calls = []
        original_setup = ConcurrentActor._setup_activity_tracking

        def tracked_setup(cls):
            setup_calls.append(threading.current_thread().name)
            time.sleep(0.01)  # Simulate some work
            original_setup()

        ConcurrentActor._setup_activity_tracking = classmethod(tracked_setup)

        # Run setup from multiple threads
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = []
            for _ in range(10):
                future = executor.submit(ConcurrentActor._setup_activity_tracking)
                futures.append(future)

            # Wait for all to complete
            for future in futures:
                future.result()

        # Should only setup once despite multiple concurrent calls
        assert hasattr(ConcurrentActor, "_activity_tracking_configured")
        assert ConcurrentActor._activity_tracking_configured is True

        # Verify method was decorated
        assert hasattr(ConcurrentActor.action_performed, "__wrapped__")

    def test_activity_setup_lock_prevents_race_conditions(self):
        """Test that the activity setup lock prevents race conditions."""

        class RaceTestActor(ActorPattern):
            __tablename__ = "test_race_actors"

            class Pattern:
                entity = "race_actor"
                reference_prefix = "RA"
                activity_triggers: ClassVar[list[str]] = ["test_method"]

            def test_method(self):
                pass

        # Simulate race condition by accessing lock
        assert hasattr(RaceTestActor, "_activity_setup_lock")
        assert isinstance(RaceTestActor._activity_setup_lock, threading.Lock)

        # Verify double-check pattern works
        RaceTestActor._setup_activity_tracking()
        initial_method = RaceTestActor.test_method

        # Second call should not re-wrap
        RaceTestActor._setup_activity_tracking()
        assert RaceTestActor.test_method is initial_method


class TestPerformanceOptimizations:
    """Test performance optimizations for activity tracking."""

    def test_signature_caching(self):
        """Test that function signatures are cached."""

        def test_function(a: int, b: str, c: float = 1.0) -> None:
            pass

        # First call should cache
        sig1 = _get_cached_signature(test_function)

        # Second call should return cached value
        sig2 = _get_cached_signature(test_function)

        # Should be the same object
        assert sig1 is sig2

        # Verify cache info
        assert hasattr(_get_cached_signature, "cache_info")
        info = _get_cached_signature.cache_info()
        assert info.hits > 0

    def test_fast_path_optimization(self):
        """Test fast path optimization for common cases."""
        from pattern_stack.atoms.patterns.decorators import _find_actor_entity

        class FastPathActor(ActorPattern):
            __tablename__ = "test_fast_path"

            class Pattern:
                entity = "fast_actor"
                reference_prefix = "FA"

            def record_activity(self):
                pass

        actor = FastPathActor(
            display_name="Fast Actor",
            actor_type="system",
        )

        # Mock to verify fast path is taken
        with patch(
            "pattern_stack.atoms.patterns.decorators._get_cached_signature"
        ) as mock_sig:
            # Fast path case: self is first argument
            result = _find_actor_entity(lambda self: None, (actor,), {}, None, None)

            # Should find actor without calling signature introspection
            assert result is actor
            mock_sig.assert_not_called()

    def test_slow_path_with_custom_param(self):
        """Test that slow path works for custom parameter names."""
        from pattern_stack.atoms.patterns.decorators import _find_actor_entity

        class SlowPathActor(ActorPattern):
            __tablename__ = "test_slow_path"

            class Pattern:
                entity = "slow_actor"
                reference_prefix = "SA"

        actor = SlowPathActor(
            display_name="Slow Actor",
            actor_type="system",
        )

        def custom_function(entity: ActorPattern, value: str):
            pass

        # Custom parameter name requires signature introspection
        result = _find_actor_entity(
            custom_function, (actor, "test"), {}, "entity", None
        )

        assert result is actor


class TestErrorHandlingAndMonitoring:
    """Test error handling and monitoring improvements."""

    def test_monitoring_hooks(self):
        """Test that monitoring hooks are called correctly."""

        # Clear existing hooks
        from pattern_stack.atoms.patterns import decorators

        decorators._activity_monitoring_hooks.clear()

        # Track hook calls
        hook_calls = []

        def test_hook(success: bool, details: str):
            hook_calls.append((success, details))

        add_activity_monitoring_hook(test_hook)

        class MonitoredActor(ActorPattern):
            __tablename__ = "test_monitored"

            class Pattern:
                entity = "monitored"
                reference_prefix = "MA"

        actor = MonitoredActor(
            display_name="Monitored",
            actor_type="system",
        )

        # Simulate successful emission
        from pattern_stack.atoms.patterns.decorators import _emit_activity_event

        with patch("pattern_stack.atoms.events.get_event_store") as mock_store:
            mock_store.return_value = MagicMock()
            _emit_activity_event(actor, "test_method", "test_activity", (), {})

        # Check that hook was called with success
        assert len(hook_calls) > 0
        success, details = hook_calls[-1]
        assert success is True
        assert "Activity event emitted" in details

    def test_activity_metrics_tracking(self):
        """Test that activity metrics are tracked correctly."""

        # Get initial metrics
        initial_metrics = get_activity_metrics()
        initial_successes = initial_metrics["successes"]
        initial_failures = initial_metrics["failures"]

        class MetricsActor(ActorPattern):
            __tablename__ = "test_metrics"

            class Pattern:
                entity = "metrics"
                reference_prefix = "MT"

        actor = MetricsActor(
            display_name="Metrics",
            actor_type="system",
        )

        from pattern_stack.atoms.patterns.decorators import _emit_activity_event

        # Successful emission
        with patch("pattern_stack.atoms.events.get_event_store") as mock_store:
            mock_store.return_value = MagicMock()
            _emit_activity_event(actor, "success", "activity", (), {})

        # Failed emission - force an error in a different way
        with patch(
            "pattern_stack.atoms.patterns.base.BasePattern._emit_event_sync"
        ) as mock_emit:
            mock_emit.side_effect = Exception("Test error")
            _emit_activity_event(actor, "failure", "activity", (), {})

        # Check metrics updated
        final_metrics = get_activity_metrics()
        assert final_metrics["successes"] > initial_successes
        assert final_metrics["failures"] > initial_failures

    def test_retry_logic_with_exponential_backoff(self):
        """Test that retry logic works with exponential backoff."""
        from pattern_stack.atoms.patterns.decorators import _emit_activity_event

        class RetryActor(ActorPattern):
            __tablename__ = "test_retry"

            class Pattern:
                entity = "retry"
                reference_prefix = "RT"

        actor = RetryActor(
            display_name="Retry",
            actor_type="system",
        )

        call_count = 0
        call_times = []

        def failing_emit(event_store, event_data):
            nonlocal call_count
            call_count += 1
            call_times.append(time.time())
            if call_count < 3:
                raise Exception("Transient error")

        with patch(
            "pattern_stack.atoms.patterns.base.BasePattern._emit_event_sync"
        ) as mock_emit:
            mock_emit.side_effect = failing_emit

            with patch("pattern_stack.atoms.events.get_event_store") as mock_store:
                mock_store.return_value = MagicMock()

                _emit_activity_event(
                    actor, "test_method", "test_activity", (), {}, max_retries=3
                )

        # Should have retried
        assert call_count == 3

        # Verify exponential backoff timing
        if len(call_times) >= 2:
            first_retry_delay = call_times[1] - call_times[0]
            assert first_retry_delay >= 0.08  # First retry after ~0.1s (with tolerance)

        if len(call_times) >= 3:
            second_retry_delay = call_times[2] - call_times[1]
            assert (
                second_retry_delay >= 0.18
            )  # Second retry after ~0.2s (with tolerance)


class TestAsyncSyncContextHandling:
    """Test improved async/sync context handling."""

    @pytest.mark.asyncio
    async def test_async_context_detection(self):
        """Test that async context is properly detected."""
        from pattern_stack.atoms.patterns.decorators import _emit_activity_event

        class AsyncContextActor(ActorPattern):
            __tablename__ = "test_async_context"

            class Pattern:
                entity = "async_context"
                reference_prefix = "AC"

        actor = AsyncContextActor(
            display_name="Async",
            actor_type="system",
        )

        # In async context
        with patch("pattern_stack.atoms.events.get_event_store") as mock_store:
            mock_store.return_value = MagicMock()
            mock_store.return_value.emit = MagicMock(return_value=asyncio.sleep(0))

            with patch("asyncio.create_task") as mock_create_task:
                _emit_activity_event(actor, "async_method", "async_activity", (), {})

                # Should use create_task in async context
                mock_create_task.assert_called_once()

    def test_sync_context_handling(self):
        """Test that sync context uses appropriate emission method."""
        from pattern_stack.atoms.patterns.decorators import _emit_activity_event

        class SyncContextActor(ActorPattern):
            __tablename__ = "test_sync_context"

            class Pattern:
                entity = "sync_context"
                reference_prefix = "SC"

        actor = SyncContextActor(
            display_name="Sync",
            actor_type="system",
        )

        # In sync context
        with (
            patch(
                "pattern_stack.atoms.patterns.base.BasePattern._emit_event_sync"
            ) as mock_emit,
            patch("pattern_stack.atoms.events.get_event_store") as mock_store,
        ):
            mock_store.return_value = MagicMock()

            _emit_activity_event(actor, "sync_method", "sync_activity", (), {})

            # Should use _emit_event_sync in sync context
            mock_emit.assert_called_once()


class TestConfigurationValidation:
    """Test configuration validation improvements."""

    def test_warning_for_invalid_triggers(self, caplog):
        """Test that warnings are issued for invalid trigger names."""

        class InvalidTriggerActor(ActorPattern):
            __tablename__ = "test_invalid_triggers"

            class Pattern:
                entity = "invalid_trigger"
                reference_prefix = "IT"
                activity_triggers: ClassVar[list[str]] = [
                    "nonexistent_method",
                    "another_missing",
                ]

            def valid_method(self):
                pass

        # Setup should issue warnings
        InvalidTriggerActor._setup_activity_tracking()

        # Check for warning in logs
        assert "no matching methods found" in caplog.text
        assert "nonexistent_method" in caplog.text
        assert "another_missing" in caplog.text

    def test_valid_trigger_variations(self):
        """Test that various trigger naming conventions are recognized."""

        class TriggerVariationsActor(ActorPattern):
            __tablename__ = "test_trigger_variations"

            class Pattern:
                entity = "trigger_variations"
                reference_prefix = "TV"
                activity_triggers: ClassVar[list[str]] = [
                    "direct",
                    "event",
                    "handler",
                    "action",
                ]

            def direct(self):
                """Direct name match."""

            def on_event(self):
                """Event handler style."""

            def handle_handler(self):
                """Handler style."""

            def do_action(self):
                """Action style."""

        TriggerVariationsActor._setup_activity_tracking()

        # All methods should be decorated
        assert hasattr(TriggerVariationsActor.direct, "__wrapped__")
        assert hasattr(TriggerVariationsActor.on_event, "__wrapped__")
        assert hasattr(TriggerVariationsActor.handle_handler, "__wrapped__")
        assert hasattr(TriggerVariationsActor.do_action, "__wrapped__")

    def test_hyphen_to_underscore_conversion(self):
        """Test that hyphens in trigger names are converted to underscores."""

        class HyphenTriggerActor(ActorPattern):
            __tablename__ = "test_hyphen_triggers"

            class Pattern:
                entity = "hyphen_trigger"
                reference_prefix = "HT"
                activity_triggers: ClassVar[list[str]] = [
                    "user-created",
                    "item-updated",
                ]

            def user_created(self):
                pass

            def item_updated(self):
                pass

        HyphenTriggerActor._setup_activity_tracking()

        # Methods should be found despite hyphen/underscore mismatch
        assert hasattr(HyphenTriggerActor.user_created, "__wrapped__")
        assert hasattr(HyphenTriggerActor.item_updated, "__wrapped__")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
