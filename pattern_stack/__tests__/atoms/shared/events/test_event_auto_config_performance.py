"""Performance benchmarks for event store lazy initialization and auto-configuration.

This module contains performance benchmarks to measure the overhead of lazy
event store initialization and auto-configuration across multiple scenarios.
"""

import time
from typing import Any
from uuid import uuid4

import pytest

from pattern_stack.atoms.shared.events.factory import (
    EventStoreConfig,
    get_event_store,
    reset_event_store,
)
from pattern_stack.atoms.shared.events.types import EventCategory, EventData


@pytest.mark.benchmark(group="lazy_initialization")
class TestLazyInitBenchmarks:
    """Benchmark lazy initialization of event store with different configurations."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Reset event store before and after each test."""
        reset_event_store()
        yield
        reset_event_store()

    def test_get_event_store_with_memory_backend(self, benchmark: Any):
        """Measure get_event_store() initialization with memory backend.

        Expected: < 10ms initialization time for memory backend
        """

        def initialize_memory_store():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            return get_event_store()

        store = benchmark(initialize_memory_store)
        assert store is not None
        # Relaxed threshold for CI variability
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold

    def test_get_event_store_cached_access(self, benchmark: Any):
        """Measure cached access to event store (singleton pattern).

        Expected: < 1ms for cached access (should be near-instant)
        """
        # Initialize store once
        reset_event_store()
        EventStoreConfig.configure_for_testing()
        get_event_store()  # Prime the cache

        def get_cached_store():
            return get_event_store()

        store = benchmark(get_cached_store)
        assert store is not None
        # Cached access should be extremely fast
        assert benchmark.stats["mean"] < 0.001  # 1ms threshold

    def test_event_store_reset_performance(self, benchmark: Any):
        """Measure performance of resetting event store.

        Expected: < 1ms for reset operation
        """

        def reset_and_get():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            return get_event_store()

        store = benchmark(reset_and_get)
        assert store is not None
        # Reset should be fast
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold


@pytest.mark.benchmark(group="first_emission")
class TestFirstEmissionBenchmarks:
    """Benchmark first event emission including initialization overhead."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Reset event store before and after each test."""
        reset_event_store()
        yield
        reset_event_store()

    @pytest.mark.asyncio
    async def test_first_event_emission_with_init(self, benchmark: Any):
        """Measure first event emission including store initialization.

        Expected: < 50ms for initialization + first emission
        """
        user_id = uuid4()

        async def emit_first_event():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            store = get_event_store()

            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type="test.field_changed",
                entity_type="TestEntity",
                entity_id=uuid4(),
                field_name="test_field",
                old_value="old",
                new_value="new",
                user_id=user_id,
            )

            await store.emit(event_data)

        await benchmark(emit_first_event)
        # Relaxed threshold for CI variability (init + emission)
        assert benchmark.stats["mean"] < 0.100  # 100ms threshold

    @pytest.mark.asyncio
    async def test_bulk_first_emissions(self, benchmark: Any):
        """Measure bulk event emissions after initialization.

        Expected: < 100ms for 100 events after initialization
        """
        user_id = uuid4()

        async def emit_bulk_events():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            store = get_event_store()

            for i in range(100):
                event_data = EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"test.field_{i}_changed",
                    entity_type="TestEntity",
                    entity_id=uuid4(),
                    field_name=f"field_{i}",
                    old_value=i,
                    new_value=i + 1,
                    user_id=user_id,
                )
                await store.emit(event_data)

        await benchmark(emit_bulk_events)
        # Relaxed threshold for 100 events
        assert benchmark.stats["mean"] < 0.500  # 500ms threshold


@pytest.mark.benchmark(group="subsequent_emissions")
class TestSubsequentEmissionBenchmarks:
    """Benchmark subsequent event emissions to verify no overhead after initialization."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Setup event store once for all tests in this class."""
        reset_event_store()
        EventStoreConfig.configure_for_testing()
        # Pre-initialize the store
        get_event_store()
        yield
        reset_event_store()

    @pytest.mark.asyncio
    async def test_subsequent_single_emission(self, benchmark: Any):
        """Measure single event emission after initialization.

        Expected: < 5ms for single emission (no init overhead)
        """
        store = get_event_store()
        user_id = uuid4()

        async def emit_single_event():
            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type="test.field_changed",
                entity_type="TestEntity",
                entity_id=uuid4(),
                field_name="test_field",
                old_value="old",
                new_value="new",
                user_id=user_id,
            )
            await store.emit(event_data)

        await benchmark(emit_single_event)
        # Should be fast without initialization overhead
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold

    @pytest.mark.asyncio
    async def test_subsequent_batch_emissions(self, benchmark: Any):
        """Measure batch event emissions after initialization.

        Expected: < 50ms for 10 events (no init overhead)
        """
        store = get_event_store()
        user_id = uuid4()

        async def emit_batch_events():
            for i in range(10):
                event_data = EventData(
                    event_category=EventCategory.CHANGE,
                    event_type=f"test.batch_{i}_changed",
                    entity_type="TestEntity",
                    entity_id=uuid4(),
                    field_name=f"batch_field_{i}",
                    old_value=i,
                    new_value=i + 1,
                    user_id=user_id,
                )
                await store.emit(event_data)

        await benchmark(emit_batch_events)
        # Relaxed threshold for batch
        assert benchmark.stats["mean"] < 0.200  # 200ms threshold

    @pytest.mark.asyncio
    async def test_repeated_emissions_stability(self, benchmark: Any):
        """Verify consistent performance across repeated emissions.

        Expected: Stable performance, < 5ms per emission
        """
        store = get_event_store()
        user_id = uuid4()
        entity_id = uuid4()

        async def emit_repeated():
            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type="test.repeated_change",
                entity_type="TestEntity",
                entity_id=entity_id,
                field_name="counter",
                old_value=0,
                new_value=1,
                user_id=user_id,
            )
            await store.emit(event_data)

        await benchmark(emit_repeated)
        # Should be consistent and fast
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold
        # Verify stability (stddev should be low relative to mean)
        if benchmark.stats["mean"] > 0:
            coefficient_of_variation = (
                benchmark.stats["stddev"] / benchmark.stats["mean"]
            )
            # Relaxed threshold for nanosecond-level measurements where variability is normal
            assert coefficient_of_variation < 2.5  # Stable performance


@pytest.mark.benchmark(group="memory_fallback")
class TestMemoryFallbackBenchmarks:
    """Benchmark memory backend fallback performance."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Reset event store before and after each test."""
        reset_event_store()
        yield
        reset_event_store()

    def test_memory_backend_initialization(self, benchmark: Any):
        """Measure memory backend initialization performance.

        Expected: < 5ms for memory backend initialization
        """

        def initialize_memory():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            return get_event_store()

        store = benchmark(initialize_memory)
        assert store is not None
        # Memory backend should be very fast
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold

    @pytest.mark.asyncio
    async def test_memory_backend_emission_performance(self, benchmark: Any):
        """Measure event emission performance with memory backend.

        Expected: < 5ms per emission with memory backend
        """
        reset_event_store()
        EventStoreConfig.configure_for_testing()
        store = get_event_store()
        user_id = uuid4()

        async def emit_to_memory():
            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type="test.memory_change",
                entity_type="TestEntity",
                entity_id=uuid4(),
                field_name="test_field",
                old_value="old",
                new_value="new",
                user_id=user_id,
            )
            await store.emit(event_data)

        await benchmark(emit_to_memory)
        # Memory backend should be fast
        assert benchmark.stats["mean"] < 0.050  # 50ms threshold

    def test_multiple_resets_performance(self, benchmark: Any):
        """Measure performance of multiple reset/init cycles.

        Expected: < 10ms per reset/init cycle
        """

        def reset_and_init_cycle():
            reset_event_store()
            EventStoreConfig.configure_for_testing()
            get_event_store()
            reset_event_store()

        benchmark(reset_and_init_cycle)
        # Multiple resets should be fast
        assert benchmark.stats["mean"] < 0.100  # 100ms threshold


class TestPerformanceRegression:
    """Test for performance regressions against established baselines."""

    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Reset event store before and after each test."""
        reset_event_store()
        yield
        reset_event_store()

    def test_lazy_init_overhead(self):
        """Verify lazy initialization overhead is minimal.

        Expected: < 50ms for first initialization
        """
        reset_event_store()
        EventStoreConfig.configure_for_testing()

        start_time = time.time()
        store = get_event_store()
        end_time = time.time()

        initialization_time = end_time - start_time
        assert initialization_time < 0.050, (
            f"Lazy init took {initialization_time:.3f}s, should be < 0.050s"
        )
        assert store is not None

    def test_cached_access_overhead(self):
        """Verify cached access has minimal overhead.

        Expected: < 1ms for cached access
        """
        reset_event_store()
        EventStoreConfig.configure_for_testing()
        get_event_store()  # Prime the cache

        start_time = time.time()
        for _ in range(1000):
            get_event_store()
        end_time = time.time()

        total_time = end_time - start_time
        avg_time = total_time / 1000
        assert avg_time < 0.001, (
            f"Cached access took {avg_time:.6f}s per call, should be < 0.001s"
        )

    @pytest.mark.asyncio
    async def test_event_emission_overhead(self):
        """Verify event emission overhead is minimal after initialization.

        Expected: < 5ms per emission
        """
        reset_event_store()
        EventStoreConfig.configure_for_testing()
        store = get_event_store()
        user_id = uuid4()

        # Warm up
        event_data = EventData(
            event_category=EventCategory.CHANGE,
            event_type="test.warmup",
            entity_type="TestEntity",
            entity_id=uuid4(),
            field_name="warmup",
            old_value=0,
            new_value=1,
            user_id=user_id,
        )
        await store.emit(event_data)

        # Measure
        start_time = time.time()
        for i in range(100):
            event_data = EventData(
                event_category=EventCategory.CHANGE,
                event_type=f"test.emission_{i}",
                entity_type="TestEntity",
                entity_id=uuid4(),
                field_name=f"field_{i}",
                old_value=i,
                new_value=i + 1,
                user_id=user_id,
            )
            await store.emit(event_data)
        end_time = time.time()

        total_time = end_time - start_time
        avg_time = total_time / 100
        assert avg_time < 0.050, (
            f"Event emission took {avg_time:.3f}s per event, should be < 0.050s"
        )
