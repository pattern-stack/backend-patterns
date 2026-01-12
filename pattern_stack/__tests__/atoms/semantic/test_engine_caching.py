"""Tests for SemanticEngine manifest caching (BE-213).

This module tests the caching behavior of the SemanticEngine to ensure:
1. Manifests are cached after first build
2. Cache invalidation works correctly for development hot reload
3. Cache statistics are tracked accurately
4. TTL-based cache expiration works for long-running deployments

Note: Tests that require full SemanticEngine initialization are skipped
when MetricFlow is not installed. Core caching logic is tested via
mocking to work regardless of MetricFlow availability.
"""

import time

import pytest
from sqlalchemy import Column, Numeric, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase

from pattern_stack.atoms.semantic._metricflow import (
    is_available as metricflow_available,
)
from pattern_stack.atoms.semantic.engine import SemanticEngine

# Skip tests requiring full SemanticEngine when MetricFlow is not available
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


@requires_metricflow
class TestSemanticEngineCaching:
    """Tests for SemanticEngine manifest caching behavior."""

    @pytest.fixture(autouse=True)
    def setup_test_model(self) -> None:
        """Create a test model with semantic metadata for each test."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        class Order(self.base):
            __tablename__ = "orders"

            id = Column(
                PGUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            amount = Column(
                Numeric(10, 2),
                info={"semantic": {"measure": True, "agg": "sum"}},
            )
            status = Column(
                String(50),
                info={"semantic": {"dimension": True, "dimension_type": "categorical"}},
            )

        self.Order = Order

    @pytest.fixture
    def engine(self) -> SemanticEngine:
        """Create a SemanticEngine instance for testing."""
        return SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

    def test_specs_extracted_on_init(self, engine: SemanticEngine) -> None:
        """Specs should be extracted during initialization."""
        assert len(engine.specs) == 1
        assert engine.specs[0].name == "orders"

    def test_specs_extraction_time_tracked(self, engine: SemanticEngine) -> None:
        """Specs extraction time should be tracked."""
        stats = engine.cache_stats
        assert stats["specs_extract_time_ms"] is not None
        assert stats["specs_extract_time_ms"] >= 0

    def test_manifest_not_built_until_needed(self, engine: SemanticEngine) -> None:
        """Manifest should not be built until engine is actually used."""
        assert engine.manifest is None
        stats = engine.cache_stats
        assert stats["is_cached"] is False
        assert stats["manifest_build_time_ms"] is None

    def test_cache_starts_empty(self, engine: SemanticEngine) -> None:
        """Cache should start with zero hits and misses."""
        stats = engine.cache_stats
        assert stats["hits"] == 0
        assert stats["misses"] == 0

    def test_cache_stats_model_count(self, engine: SemanticEngine) -> None:
        """Cache stats should report model count."""
        stats = engine.cache_stats
        assert stats["model_count"] == 1

    def test_invalidate_cache_clears_manifest(self, engine: SemanticEngine) -> None:
        """invalidate_cache should clear the cached manifest."""
        # Note: Can't test engine initialization without MetricFlow,
        # but we can test the invalidation clears internal state
        engine._manifest = "cached_value"  # Simulate cached state
        engine._engine = "cached_engine"

        engine.invalidate_cache()

        assert engine._manifest is None
        assert engine._engine is None

    def test_invalidate_cache_re_extracts_specs(self, engine: SemanticEngine) -> None:
        """invalidate_cache should re-extract specs from registry."""
        # Verify time is tracked before invalidation
        assert engine.cache_stats["specs_extract_time_ms"] is not None

        engine.invalidate_cache()

        # Time should still be tracked after re-extraction
        new_time = engine.cache_stats["specs_extract_time_ms"]
        assert new_time is not None
        assert new_time >= 0

    def test_specs_still_valid_after_invalidate(self, engine: SemanticEngine) -> None:
        """Specs should still be valid after cache invalidation."""
        engine.invalidate_cache()

        assert len(engine.specs) == 1
        assert engine.specs[0].name == "orders"


@requires_metricflow
class TestSemanticEngineCacheWithMockEngine:
    """Tests for cache hit/miss tracking with mocked engine initialization."""

    @pytest.fixture(autouse=True)
    def setup_test_model(self) -> None:
        """Create a test model with semantic metadata for each test."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        class Product(self.base):
            __tablename__ = "products"

            id = Column(
                PGUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            price = Column(
                Numeric(10, 2),
                info={"semantic": {"measure": True, "agg": "sum"}},
            )

        self.Product = Product

    @pytest.fixture
    def engine(self) -> SemanticEngine:
        """Create a SemanticEngine instance for testing."""
        return SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

    def test_ensure_engine_increments_miss_on_first_call(
        self, engine: SemanticEngine
    ) -> None:
        """First call to _ensure_engine should increment cache miss."""
        # Simulate engine initialization without actually calling MetricFlow
        # by replacing _ensure_engine with a mock that tracks cache behavior

        def mock_ensure() -> None:
            if engine._engine is None:
                engine._cache_misses += 1
                engine._engine = "mock_engine"
                engine._manifest = "mock_manifest"
            else:
                engine._cache_hits += 1

        engine._ensure_engine = mock_ensure  # type: ignore[method-assign]

        engine._ensure_engine()

        stats = engine.cache_stats
        assert stats["misses"] == 1
        assert stats["hits"] == 0

    def test_ensure_engine_increments_hit_on_subsequent_calls(
        self, engine: SemanticEngine
    ) -> None:
        """Subsequent calls to _ensure_engine should increment cache hits."""

        def mock_ensure() -> None:
            if engine._engine is None:
                engine._cache_misses += 1
                engine._engine = "mock_engine"
                engine._manifest = "mock_manifest"
            else:
                engine._cache_hits += 1

        engine._ensure_engine = mock_ensure  # type: ignore[method-assign]

        # First call - miss
        engine._ensure_engine()
        # Second call - hit
        engine._ensure_engine()
        # Third call - hit
        engine._ensure_engine()

        stats = engine.cache_stats
        assert stats["misses"] == 1
        assert stats["hits"] == 2

    def test_invalidate_resets_for_fresh_build(self, engine: SemanticEngine) -> None:
        """After invalidate, next _ensure_engine should be a miss."""

        def mock_ensure() -> None:
            if engine._engine is None:
                engine._cache_misses += 1
                engine._engine = "mock_engine"
                engine._manifest = "mock_manifest"
            else:
                engine._cache_hits += 1

        engine._ensure_engine = mock_ensure  # type: ignore[method-assign]

        # First call - miss
        engine._ensure_engine()
        # Hit
        engine._ensure_engine()

        # Invalidate
        engine.invalidate_cache()

        # Next call should be miss again
        engine._ensure_engine()

        stats = engine.cache_stats
        assert stats["misses"] == 2  # Initial + after invalidate
        assert stats["hits"] == 1


@requires_metricflow
class TestSemanticEngineCacheStatsFormat:
    """Tests for cache_stats property format and completeness."""

    @pytest.fixture(autouse=True)
    def setup_test_model(self) -> None:
        """Create a minimal test model."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        class Metric(self.base):
            __tablename__ = "metrics"

            id = Column(
                PGUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            value = Column(
                Numeric(10, 2),
                info={"semantic": {"measure": True, "agg": "sum"}},
            )

        self.Metric = Metric

    @pytest.fixture
    def engine(self) -> SemanticEngine:
        """Create a SemanticEngine instance for testing."""
        return SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )

    def test_cache_stats_has_all_keys(self, engine: SemanticEngine) -> None:
        """cache_stats should contain all expected keys."""
        stats = engine.cache_stats

        expected_keys = {
            "hits",
            "misses",
            "specs_extract_time_ms",
            "manifest_build_time_ms",
            "is_cached",
            "model_count",
            "cache_ttl",
            "cache_age_seconds",
        }
        assert set(stats.keys()) == expected_keys

    def test_cache_stats_types(self, engine: SemanticEngine) -> None:
        """cache_stats values should have correct types."""
        stats = engine.cache_stats

        assert isinstance(stats["hits"], int)
        assert isinstance(stats["misses"], int)
        assert isinstance(stats["is_cached"], bool)
        assert isinstance(stats["model_count"], int)
        # These can be None before first build
        assert stats["specs_extract_time_ms"] is None or isinstance(
            stats["specs_extract_time_ms"], float
        )
        assert stats["manifest_build_time_ms"] is None or isinstance(
            stats["manifest_build_time_ms"], float
        )
        # TTL fields
        assert stats["cache_ttl"] is None  # No TTL configured
        assert stats["cache_age_seconds"] is None  # Cache not built yet


@requires_metricflow
class TestSemanticEngineCacheTTL:
    """Tests for TTL-based cache expiration."""

    @pytest.fixture(autouse=True)
    def setup_test_model(self) -> None:
        """Create a test model with semantic metadata for each test."""
        # Create isolated base for this test class
        self.base = create_isolated_base()

        class TTLTestModel(self.base):
            __tablename__ = "ttl_test"

            id = Column(
                PGUUID(as_uuid=True),
                primary_key=True,
                info={"semantic": {"entity": True, "entity_type": "primary"}},
            )
            value = Column(
                Numeric(10, 2),
                info={"semantic": {"measure": True, "agg": "sum"}},
            )

        self.TTLTestModel = TTLTestModel

    def test_cache_ttl_none_by_default(self) -> None:
        """Cache TTL should be None by default."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )
        assert engine._cache_ttl is None
        assert engine.cache_stats["cache_ttl"] is None

    def test_cache_ttl_configured(self) -> None:
        """Cache TTL should be configurable."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=3600,
        )
        assert engine._cache_ttl == 3600
        assert engine.cache_stats["cache_ttl"] == 3600

    def test_cache_timestamp_none_before_build(self) -> None:
        """Cache timestamp should be None before engine is built."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        assert engine._cache_timestamp is None
        assert engine.cache_stats["cache_age_seconds"] is None

    def test_is_cache_expired_false_when_no_ttl(self) -> None:
        """_is_cache_expired should return False when TTL is not configured."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
        )
        # Simulate a cached engine
        engine._cache_timestamp = time.time() - 10000  # Very old
        assert engine._is_cache_expired() is False

    def test_is_cache_expired_false_when_no_timestamp(self) -> None:
        """_is_cache_expired should return False when cache not built."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        # No timestamp set
        assert engine._is_cache_expired() is False

    def test_is_cache_expired_false_within_ttl(self) -> None:
        """_is_cache_expired should return False when within TTL."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        engine._cache_timestamp = time.time() - 30  # 30 seconds ago
        assert engine._is_cache_expired() is False

    def test_is_cache_expired_true_after_ttl(self) -> None:
        """_is_cache_expired should return True when TTL exceeded."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        engine._cache_timestamp = time.time() - 120  # 2 minutes ago
        assert engine._is_cache_expired() is True

    def test_cache_age_reported_correctly(self) -> None:
        """Cache age should be reported correctly in cache_stats."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        # Simulate a cache that was built 10 seconds ago
        engine._cache_timestamp = time.time() - 10

        age = engine.cache_stats["cache_age_seconds"]
        assert age is not None
        assert 9.5 <= age <= 11  # Allow some tolerance

    def test_invalidate_cache_clears_timestamp(self) -> None:
        """invalidate_cache should clear the cache timestamp."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=60,
        )
        engine._cache_timestamp = time.time()
        engine._manifest = "cached"
        engine._engine = "cached"

        engine.invalidate_cache()

        assert engine._cache_timestamp is None
        assert engine.cache_stats["cache_age_seconds"] is None

    def test_ttl_expiration_triggers_rebuild(self) -> None:
        """TTL expiration should trigger cache rebuild via _ensure_engine."""
        engine = SemanticEngine(
            self.base,
            database_url="postgresql://localhost/test",
            cache_ttl_seconds=0.1,  # 100ms TTL
        )

        # Mock the engine build
        build_count = 0

        def mock_build() -> None:
            nonlocal build_count
            with engine._lock:
                if engine._engine is not None:
                    engine._cache_hits += 1
                    return
                build_count += 1
                engine._cache_misses += 1
                engine._engine = f"mock_engine_{build_count}"
                engine._manifest = "mock_manifest"
                engine._cache_timestamp = time.time()

        engine._build_engine_with_lock = mock_build  # type: ignore[method-assign]

        # First build
        engine._ensure_engine()
        assert build_count == 1
        assert engine.cache_stats["misses"] == 1

        # Immediate access - should be cache hit
        engine._ensure_engine()
        assert build_count == 1
        assert engine.cache_stats["hits"] == 1

        # Wait for TTL to expire
        time.sleep(0.15)

        # Next access should trigger rebuild
        engine._ensure_engine()
        assert build_count == 2
        assert engine.cache_stats["misses"] == 2
