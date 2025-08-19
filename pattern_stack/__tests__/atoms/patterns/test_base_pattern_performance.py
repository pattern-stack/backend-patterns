"""Performance benchmarks for BasePattern change tracking.

These tests measure the overhead and performance characteristics of
change tracking to ensure it doesn't significantly impact application
performance.
"""

import time
import uuid
from decimal import Decimal
from typing import Any

import pytest

from pattern_stack.atoms.events.backends.memory import MemoryEventStore
from pattern_stack.atoms.events.factory import EventStoreConfig, reset_event_store
from pattern_stack.atoms.patterns.base import BasePattern
from pattern_stack.atoms.patterns.context import ContextManager
from pattern_stack.atoms.patterns.fields import Field


@pytest.mark.benchmark
class TestChangeTrackingPerformance:
    """Performance benchmarks for change tracking."""

    @pytest.fixture(autouse=True)
    def setup_memory_store(self):
        """Use memory store for performance tests."""
        reset_event_store()
        EventStoreConfig.backend = "memory"
        yield
        reset_event_store()

    @pytest.fixture
    def pattern_with_tracking(self):
        """Create a pattern with change tracking enabled."""

        class TrackedPattern(BasePattern):
            __tablename__ = f"tracked_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes = True

            name = Field(str)
            value = Field(int)
            data = Field(dict)

            def validate(self) -> None:
                pass

        return TrackedPattern

    @pytest.fixture
    def pattern_without_tracking(self):
        """Create a pattern with change tracking disabled."""

        class UntrackedPattern(BasePattern):
            __tablename__ = f"untracked_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes = False

            name = Field(str)
            value = Field(int)
            data = Field(dict)

            def validate(self) -> None:
                pass

        return UntrackedPattern

    def test_creation_overhead(
        self, pattern_with_tracking, pattern_without_tracking, benchmark
    ):
        """Measure overhead of change tracking during entity creation."""
        user_id = uuid.uuid4()

        def create_with_tracking():
            with ContextManager(user_id=user_id):
                entity = pattern_with_tracking()
                entity.name = "Test"
                entity.value = 100
                entity.data = {"key": "value"}
                # Simulate save (triggers after_insert)
                entity.id = uuid.uuid4()

        def create_without_tracking():
            with ContextManager(user_id=user_id):
                entity = pattern_without_tracking()
                entity.name = "Test"
                entity.value = 100
                entity.data = {"key": "value"}
                entity.id = uuid.uuid4()

        # Benchmark both
        time_with = benchmark(create_with_tracking)
        time_without = benchmark(create_without_tracking)

        # Change tracking should add less than 50% overhead
        overhead_ratio = time_with / time_without if time_without > 0 else 1
        assert overhead_ratio < 1.5, f"Too much overhead: {overhead_ratio:.2f}x"

    def test_update_overhead(
        self, pattern_with_tracking, pattern_without_tracking, benchmark
    ):
        """Measure overhead of change tracking during updates."""
        user_id = uuid.uuid4()

        # Create entities
        tracked = pattern_with_tracking()
        tracked.id = uuid.uuid4()
        tracked.name = "Initial"
        tracked.value = 1

        untracked = pattern_without_tracking()
        untracked.id = uuid.uuid4()
        untracked.name = "Initial"
        untracked.value = 1

        def update_with_tracking():
            with ContextManager(user_id=user_id):
                tracked.name = f"Updated {time.time()}"
                tracked.value += 1
                # Simulate save (triggers before_update, after_update)
                tracked._pending_changes = {"name": {"old": "Initial", "new": tracked.name}}

        def update_without_tracking():
            with ContextManager(user_id=user_id):
                untracked.name = f"Updated {time.time()}"
                untracked.value += 1

        # Benchmark both
        time_with = benchmark(update_with_tracking)
        time_without = benchmark(update_without_tracking)

        # Update tracking should add less than 100% overhead
        overhead_ratio = time_with / time_without if time_without > 0 else 1
        assert overhead_ratio < 2.0, f"Too much overhead: {overhead_ratio:.2f}x"

    def test_bulk_operations_performance(self, pattern_with_tracking, benchmark):
        """Test performance with bulk operations."""
        user_id = uuid.uuid4()

        def bulk_create_and_update(count: int):
            entities = []
            with ContextManager(user_id=user_id):
                # Create entities
                for i in range(count):
                    entity = pattern_with_tracking()
                    entity.id = uuid.uuid4()
                    entity.name = f"Entity {i}"
                    entity.value = i
                    entities.append(entity)

                # Update all entities
                for entity in entities:
                    entity.value *= 2
                    entity.name = f"Updated {entity.name}"

            return entities

        # Benchmark different scales
        result_100 = benchmark(lambda: bulk_create_and_update(100))
        result_1000 = benchmark(lambda: bulk_create_and_update(1000))

        # Performance should scale linearly (10x entities = ~10x time)
        time_100 = benchmark.stats["mean"]
        time_1000 = benchmark.stats["mean"]
        scaling_factor = time_1000 / time_100 if time_100 > 0 else 1

        # Allow up to 20% non-linear scaling overhead
        assert 8 <= scaling_factor <= 12, f"Non-linear scaling: {scaling_factor:.2f}x"

    def test_serialization_performance(self, benchmark):
        """Test performance of value serialization."""
        
        test_values = [
            None,
            "string value",
            12345,
            3.14159,
            True,
            uuid.uuid4(),
            Decimal("99.99"),
            {"nested": {"data": ["with", "arrays"]}},
            [1, 2, 3, 4, 5] * 100,  # Large list
        ]

        def serialize_all():
            results = []
            for value in test_values * 100:  # Repeat for better measurement
                results.append(BasePattern._serialize_value(value))
            return results

        results = benchmark(serialize_all)
        
        # Should handle 900 serializations quickly
        assert len(results) == 900
        assert benchmark.stats["mean"] < 0.1  # Less than 100ms

    def test_memory_usage(self, pattern_with_tracking):
        """Test memory usage with many tracked changes."""
        import tracemalloc

        tracemalloc.start()
        snapshot_start = tracemalloc.take_snapshot()

        user_id = uuid.uuid4()
        entities = []

        with ContextManager(user_id=user_id):
            # Create many entities with changes
            for i in range(1000):
                entity = pattern_with_tracking()
                entity.id = uuid.uuid4()
                entity.name = f"Entity {i}" * 10  # Larger strings
                entity.value = i
                entity.data = {"index": i, "data": "x" * 1000}
                entities.append(entity)

                # Simulate multiple updates
                for j in range(5):
                    entity.value = i * j
                    entity.name = f"Update {j}: {entity.name}"

        snapshot_end = tracemalloc.take_snapshot()
        tracemalloc.stop()

        # Calculate memory usage
        top_stats = snapshot_end.compare_to(snapshot_start, 'lineno')
        total_memory = sum(stat.size_diff for stat in top_stats)

        # Memory usage should be reasonable (< 100MB for 1000 entities)
        mb_used = total_memory / (1024 * 1024)
        assert mb_used < 100, f"Excessive memory usage: {mb_used:.2f} MB"

    @pytest.mark.asyncio
    async def test_event_query_performance(self, pattern_with_tracking):
        """Test performance of querying change history."""
        from pattern_stack.atoms.events.factory import get_event_store
        from pattern_stack.atoms.events.types import EventCategory, EventData

        store = get_event_store()
        user_id = uuid.uuid4()

        # Create entity with many changes
        entity = pattern_with_tracking()
        entity.id = uuid.uuid4()

        # Generate many events
        for i in range(1000):
            await store.emit(
                EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"test.field{i % 10}_changed",
                    entity_type="TestEntity",
                    entity_id=entity.id,
                    field_name=f"field{i % 10}",
                    old_value=i,
                    new_value=i + 1,
                    user_id=user_id,
                )
            )

        # Measure query performance
        start = time.time()
        changes = await entity.get_changes(limit=100)
        query_time = time.time() - start

        assert len(changes) == 100
        assert query_time < 0.1  # Should be fast even with 1000 events

        # Test field history query
        start = time.time()
        history = await entity.get_field_history("field0", limit=50)
        history_time = time.time() - start

        assert len(history) <= 50
        assert history_time < 0.05  # Field-specific queries should be faster

    def test_concurrent_access_performance(self, pattern_with_tracking):
        """Test performance under concurrent access."""
        import asyncio
        import threading

        entities = []
        for i in range(10):
            entity = pattern_with_tracking()
            entity.id = uuid.uuid4()
            entity.name = f"Entity {i}"
            entity.value = 0
            entities.append(entity)

        def update_entity(entity, iterations):
            """Update entity multiple times."""
            user_id = uuid.uuid4()
            with ContextManager(user_id=user_id):
                for _ in range(iterations):
                    entity.value += 1
                    entity.name = f"Updated at {time.time()}"

        # Create threads for concurrent updates
        threads = []
        start = time.time()

        for entity in entities:
            thread = threading.Thread(
                target=update_entity,
                args=(entity, 100)
            )
            threads.append(thread)
            thread.start()

        # Wait for all threads
        for thread in threads:
            thread.join()

        elapsed = time.time() - start

        # Should handle concurrent updates efficiently
        assert elapsed < 2.0  # 10 threads x 100 updates in under 2 seconds

    def test_pattern_registration_performance(self, benchmark):
        """Test performance of pattern registration."""

        def create_and_register_pattern():
            """Create a new pattern class with registration."""
            
            class DynamicPattern(BasePattern):
                __tablename__ = f"dynamic_{uuid.uuid4().hex[:8]}"
                __abstract__ = False

                class Pattern:
                    entity = "dynamic"
                    track_changes = True
                    features = ["audit", "validation"]

                field1 = Field(str)
                field2 = Field(int)
                field3 = Field(dict)

                def validate(self) -> None:
                    pass

            return DynamicPattern

        # Benchmark pattern creation
        result = benchmark(create_and_register_pattern)

        # Pattern registration should be fast
        assert benchmark.stats["mean"] < 0.01  # Less than 10ms

    def test_selective_tracking_performance(self, benchmark):
        """Test performance with selective field tracking."""

        class SelectivePattern(BasePattern):
            __tablename__ = f"selective_{uuid.uuid4().hex[:8]}"
            __abstract__ = False

            class Pattern:
                track_changes_fields = ["important"]  # Only track one field

            important = Field(str)
            untracked1 = Field(str)
            untracked2 = Field(str)
            untracked3 = Field(str)

            def validate(self) -> None:
                pass

        entity = SelectivePattern()
        entity.id = uuid.uuid4()
        user_id = uuid.uuid4()

        def update_all_fields():
            with ContextManager(user_id=user_id):
                entity.important = f"Important {time.time()}"
                entity.untracked1 = f"Untracked1 {time.time()}"
                entity.untracked2 = f"Untracked2 {time.time()}"
                entity.untracked3 = f"Untracked3 {time.time()}"

        # Should be fast since only one field is tracked
        result = benchmark(update_all_fields)
        assert benchmark.stats["mean"] < 0.001  # Less than 1ms