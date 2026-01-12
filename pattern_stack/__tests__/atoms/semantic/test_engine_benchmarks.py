"""Performance benchmarks for SemanticEngine caching (BE-213).

This module contains performance benchmarks to verify that manifest caching
improves performance and to establish baselines for spec extraction and
manifest building times.
"""

import time
from typing import Any

import pytest
from sqlalchemy import Column, Numeric
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase

from pattern_stack.atoms.semantic._metricflow import (
    is_available as metricflow_available,
)
from pattern_stack.atoms.semantic.engine import SemanticEngine

requires_metricflow = pytest.mark.skipif(
    not metricflow_available(),
    reason="MetricFlow not installed",
)


def create_isolated_base() -> type[DeclarativeBase]:
    """Create a new isolated DeclarativeBase for test isolation.

    Each test class should use its own base to avoid registry pollution
    when tests run in parallel.
    """

    class IsolatedBase(DeclarativeBase):
        pass

    return IsolatedBase


def create_model_with_measures(base: type, table_name: str, num_measures: int) -> type:
    """Create a model with the specified number of measures."""
    columns: dict[str, Any] = {
        "__tablename__": table_name,
        "id": Column(
            PGUUID(as_uuid=True),
            primary_key=True,
            info={"semantic": {"entity": True, "entity_type": "primary"}},
        ),
    }
    for i in range(num_measures):
        columns[f"measure_{i}"] = Column(
            Numeric(10, 2),
            info={"semantic": {"measure": True, "agg": "sum"}},
        )
    return type(f"BenchmarkModel_{table_name}", (base,), columns)


@requires_metricflow
@pytest.mark.benchmark(group="semantic_caching")
class TestSemanticEngineCachingBenchmarks:
    """Benchmark tests for SemanticEngine caching behavior."""

    @pytest.fixture(autouse=True)
    def setup_test_models(self) -> None:
        """Create test models for benchmarking with isolated base."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        # Create 5 models with semantic metadata
        # Store references to prevent garbage collection
        self.models = [
            create_model_with_measures(self.base, f"benchmark_table_{i}", 3)
            for i in range(5)
        ]

    def test_specs_extraction_performance(self, benchmark: Any) -> None:
        """Benchmark spec extraction from SQLAlchemy registry."""
        base = self.base

        def extract_specs() -> int:
            engine = SemanticEngine(
                base,
                database_url="postgresql://localhost/test",
            )
            return len(engine.specs)

        result = benchmark(extract_specs)
        assert result == 5  # Should find all 5 models

    def test_cache_hit_vs_miss_performance(self, benchmark: Any) -> None:
        """Benchmark the difference between cache hits and cache misses."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        # Simulate engine operations with mocked _ensure_engine
        def mock_ensure() -> None:
            if engine._engine is None:
                engine._cache_misses += 1
                engine._engine = "mock_engine"
                engine._manifest = "mock_manifest"
            else:
                engine._cache_hits += 1

        engine._ensure_engine = mock_ensure  # type: ignore[method-assign]

        # First call is a miss
        engine._ensure_engine()

        def cache_hit_operation() -> int:
            engine._ensure_engine()
            return engine._cache_hits

        result = benchmark(cache_hit_operation)
        assert result > 0  # Should have recorded hits

    def test_invalidate_cache_performance(self, benchmark: Any) -> None:
        """Benchmark cache invalidation speed."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        def invalidate_and_re_extract() -> int:
            engine.invalidate_cache()
            return len(engine.specs)

        result = benchmark(invalidate_and_re_extract)
        assert result == 5  # Should still find all models


@requires_metricflow
class TestSemanticEnginePerformanceRequirements:
    """Test that caching meets performance requirements."""

    @pytest.fixture(autouse=True)
    def setup_test_models(self) -> None:
        """Create test models for performance testing with isolated base."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        # Create 10 models with semantic metadata
        # Store references to prevent garbage collection
        self.models = [
            create_model_with_measures(self.base, f"perf_table_{i}", 5)
            for i in range(10)
        ]

    def test_specs_extraction_under_100ms(self) -> None:
        """Spec extraction should complete in under 100ms for 10 models."""
        start = time.perf_counter()
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert len(engine.specs) == 10
        assert elapsed_ms < 100, (
            f"Spec extraction took {elapsed_ms:.2f}ms, should be < 100ms"
        )
        # Verify timing is tracked
        assert engine.cache_stats["specs_extract_time_ms"] is not None

    def test_cache_stats_timing_accuracy(self) -> None:
        """Cache stats should accurately track timing."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        stats = engine.cache_stats
        assert stats["specs_extract_time_ms"] is not None
        assert stats["specs_extract_time_ms"] > 0  # Should take some time
        assert stats["specs_extract_time_ms"] < 1000  # But not too long

    def test_repeated_access_uses_cache(self) -> None:
        """Repeated access to specs should use cached value."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        # Access specs multiple times
        specs1 = engine.specs
        specs2 = engine.specs
        specs3 = engine.specs

        # All should return same instance (not re-extracted)
        assert specs1 is specs2 is specs3

    def test_invalidate_re_extracts(self) -> None:
        """invalidate_cache should re-extract specs."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        original_specs = engine.specs
        original_count = len(original_specs)

        engine.invalidate_cache()

        new_specs = engine.specs
        new_extract_time = engine.cache_stats["specs_extract_time_ms"]

        # New specs should be a different list (re-extracted)
        assert new_specs is not original_specs
        # Both should have same content
        assert len(new_specs) == original_count
        # New timing should be recorded
        assert new_extract_time is not None

    def test_cache_stats_after_invalidation(self) -> None:
        """Cache stats should be correct after invalidation."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

        # Mock engine to track hits/misses
        def mock_ensure() -> None:
            if engine._engine is None:
                engine._cache_misses += 1
                engine._engine = "mock_engine"
                engine._manifest = "mock_manifest"
            else:
                engine._cache_hits += 1

        engine._ensure_engine = mock_ensure  # type: ignore[method-assign]

        # First access - miss
        engine._ensure_engine()
        assert engine.cache_stats["misses"] == 1
        assert engine.cache_stats["hits"] == 0

        # Second access - hit
        engine._ensure_engine()
        assert engine.cache_stats["misses"] == 1
        assert engine.cache_stats["hits"] == 1

        # Invalidate
        engine.invalidate_cache()
        assert engine.cache_stats["is_cached"] is False

        # Next access after invalidation - miss
        engine._ensure_engine()
        assert engine.cache_stats["misses"] == 2
        assert engine.cache_stats["hits"] == 1
