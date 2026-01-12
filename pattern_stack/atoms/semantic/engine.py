"""SemanticEngine - Query engine wrapper for MetricFlow.

This module provides a thin wrapper around MetricFlow's query engine,
exposing a simple interface for executing metric queries.

Usage:
    from pattern_stack.atoms.semantic import SemanticEngine
    from my_app.database import Base

    # Auto-discovers models with semantic metadata from SQLAlchemy registry
    engine = SemanticEngine(Base, database_url=...)
    result = await engine.query(MetricQuery(metrics=["revenue"], group_by=["region"]))

Note: Requires `metricflow` and `dbt-semantic-interfaces` packages to be installed.

Caching:
    The engine caches the semantic manifest after first build for performance.
    During development with hot reload, use invalidate_cache() to refresh.
    For long-running production deployments, use cache_ttl_seconds to enable
    automatic cache expiration and rebuild.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import TYPE_CHECKING, Any

from pattern_stack.atoms.semantic._metricflow import (
    MetricFlowNotAvailableError,
    get_components,
    get_import_error,
    is_available,
    require_metricflow,
)
from pattern_stack.atoms.semantic.filters import (
    FilterValidationError,
    build_where_constraints,
    validate_filter_references,
)
from pattern_stack.atoms.semantic.manifest import (
    SemanticModelSpec,
    build_pydantic_manifest,
    extract_semantic_model,
)
from pattern_stack.atoms.semantic.query import (
    DimensionDefinition,
    MetricDefinition,
    MetricQuery,
    MetricResult,
)

if TYPE_CHECKING:
    from sqlalchemy.orm import DeclarativeBase

logger = logging.getLogger(__name__)


class SemanticEngineError(Exception):
    """Base exception for semantic engine errors."""


class SemanticEngine:
    """Query engine for the semantic layer.

    Wraps MetricFlow to provide a simple interface for executing metric queries
    against Pattern Stack models with semantic metadata.

    The engine auto-discovers models with semantic metadata from the SQLAlchemy
    registry at initialization time. Models need Fields with measure=True,
    dimension=True, or entity=True to be discovered.

    Caching:
        The manifest is cached after first extraction to avoid re-processing
        on each query. Use invalidate_cache() to force re-extraction during
        development with hot reload. For production deployments, use
        cache_ttl_seconds to enable automatic cache expiration - the cache
        will be rebuilt when TTL expires and the engine is next accessed.
        Cache metrics are available via cache_stats property.

    Args:
        base_class: SQLAlchemy declarative base class - models are auto-discovered
        database_url: Database connection URL for query execution
        schema: Optional schema name for table references
        cache_ttl_seconds: Optional TTL for automatic cache expiration

    Example:
        from my_app.database import Base

        engine = SemanticEngine(
            Base,
            database_url="postgresql://localhost/mydb",
        )

        # Query metrics
        result = await engine.query(MetricQuery(
            metrics=["total_revenue", "order_count"],
            group_by=["customer__region"],
        ))

        # List available metrics
        metrics = engine.list_metrics()

        # During development, refresh after model changes
        engine.invalidate_cache()

        # For production with TTL-based expiration
        engine = SemanticEngine(
            Base,
            database_url="postgresql://localhost/mydb",
            cache_ttl_seconds=3600,  # Rebuild cache every hour
        )
    """

    def __init__(
        self,
        base_class: type[DeclarativeBase],
        database_url: str,
        *,
        schema: str | None = None,
        cache_ttl_seconds: float | None = None,
    ) -> None:
        """Initialize the semantic engine.

        Args:
            base_class: SQLAlchemy declarative base class (e.g., Base).
                Models with semantic metadata are auto-discovered from registry.
            database_url: Database connection URL
            schema: Optional schema name for table references
            cache_ttl_seconds: Optional TTL for cache expiration in seconds.
                If None (default), cache never expires automatically.
                Set this for long-running production deployments where
                models may change. The cache will be automatically rebuilt
                when TTL expires and the engine is next accessed.

        Raises:
            MetricFlowNotAvailableError: If MetricFlow is not installed
        """
        require_metricflow()

        self._base_class = base_class
        self._database_url = database_url
        self._schema = schema

        # Cache TTL configuration
        self._cache_ttl = cache_ttl_seconds
        self._cache_timestamp: float | None = None

        # Cache state tracking
        self._cache_hits = 0
        self._cache_misses = 0
        self._manifest_build_time_ms: float | None = None
        self._specs_extract_time_ms: float | None = None

        # Thread safety lock for engine initialization
        self._lock = threading.Lock()

        # Auto-discover and extract semantic models (with timing)
        start = time.perf_counter()
        self._specs = self._discover_and_extract_specs()
        self._specs_extract_time_ms = (time.perf_counter() - start) * 1000

        # Lazy initialization for engine components (cached after first build)
        self._manifest: Any | None = None
        self._engine: Any | None = None

    def _discover_and_extract_specs(self) -> list[SemanticModelSpec]:
        """Discover models with semantic metadata and extract their specs.

        Returns:
            List of SemanticModelSpec for discovered models.
        """
        models = self._discover_semantic_models()
        specs = [
            spec
            for model in models
            if (spec := extract_semantic_model(model)) is not None
        ]

        if not specs:
            logger.warning(
                "No semantic metadata found in registered models. "
                "Ensure models have Fields with measure=True, dimension=True, or entity=True."
            )
        else:
            logger.info(
                "Discovered %d models with semantic metadata: %s",
                len(specs),
                [s.name for s in specs],
            )

        return specs

    def _discover_semantic_models(self) -> list[type[DeclarativeBase]]:
        """Discover models with semantic metadata from SQLAlchemy registry.

        Returns:
            List of model classes that have semantic metadata on their columns.
        """
        if not hasattr(self._base_class, "registry"):
            logger.warning(
                "Base class %s does not have a registry. Cannot discover models.",
                self._base_class.__name__,
            )
            return []

        semantic_models: list[type[DeclarativeBase]] = []

        for mapper in self._base_class.registry.mappers:
            model_class = mapper.class_
            if self._has_semantic_metadata(mapper):
                semantic_models.append(model_class)
                logger.debug(
                    "Found model with semantic metadata: %s",
                    model_class.__name__,
                )

        return semantic_models

    @staticmethod
    def _has_semantic_metadata(mapper: Any) -> bool:
        """Check if a mapper's model has any semantic metadata."""
        return any(column.info.get("semantic") for column in mapper.columns)

    @property
    def specs(self) -> list[SemanticModelSpec]:
        """Get the extracted semantic model specifications."""
        return self._specs

    @property
    def manifest(self) -> Any | None:
        """Get the cached pydantic manifest, if built.

        Returns None if the manifest hasn't been built yet.
        Use _ensure_engine() to trigger manifest build.
        """
        return self._manifest

    @property
    def cache_stats(self) -> dict[str, Any]:
        """Get cache statistics for monitoring and debugging.

        Returns:
            Dictionary with cache metrics:
            - hits: Number of times cached manifest was reused
            - misses: Number of times manifest was (re)built
            - specs_extract_time_ms: Time to extract specs from models
            - manifest_build_time_ms: Time to build pydantic manifest
            - is_cached: Whether manifest is currently cached
            - model_count: Number of models with semantic metadata
            - cache_ttl: Configured TTL in seconds (None if no TTL)
            - cache_age_seconds: Time since cache was built (None if not cached)
        """
        cache_age: float | None = None
        if self._cache_timestamp is not None:
            cache_age = time.time() - self._cache_timestamp

        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "specs_extract_time_ms": self._specs_extract_time_ms,
            "manifest_build_time_ms": self._manifest_build_time_ms,
            "is_cached": self._manifest is not None,
            "model_count": len(self._specs),
            "cache_ttl": self._cache_ttl,
            "cache_age_seconds": cache_age,
        }

    def _is_cache_expired(self) -> bool:
        """Check if cache has expired based on TTL.

        Returns:
            True if TTL is configured and cache has exceeded TTL, False otherwise.
        """
        if self._cache_ttl is None or self._cache_timestamp is None:
            return False
        return time.time() - self._cache_timestamp > self._cache_ttl

    def invalidate_cache(self) -> None:
        """Invalidate the cached manifest, forcing rebuild on next access.

        Use this during development with hot reload when models change.
        The specs will be re-extracted from the SQLAlchemy registry
        and the manifest will be rebuilt on the next query.

        Note: This also resets the cache timestamp, so TTL-based expiration
        will restart from the next build.

        Example:
            # After model changes during development
            engine.invalidate_cache()
            # Next query will use fresh manifest
            result = await engine.query(...)
        """
        self._manifest = None
        self._engine = None
        self._cache_timestamp = None
        # Re-extract specs in case models changed
        start = time.perf_counter()
        self._specs = self._discover_and_extract_specs()
        self._specs_extract_time_ms = (time.perf_counter() - start) * 1000
        logger.debug(
            "Cache invalidated, specs re-extracted in %.2fms",
            self._specs_extract_time_ms,
        )

    def _ensure_engine(self) -> None:
        """Lazily initialize the MetricFlow engine.

        Caches the manifest after first build. Subsequent calls return
        immediately (cache hit) unless invalidate_cache() was called or
        the cache TTL has expired.

        Uses double-check locking pattern for thread safety - multiple
        concurrent requests will not trigger duplicate manifest builds.
        """
        # Check if cache has expired and needs rebuild
        if self._is_cache_expired():
            logger.debug(
                "Cache TTL expired (age: %.1fs, ttl: %.1fs), rebuilding",
                time.time() - (self._cache_timestamp or 0),
                self._cache_ttl or 0,
            )
            self._manifest = None
            self._engine = None
            self._cache_timestamp = None

        # Fast path check without lock (if already cached, return immediately)
        if self._engine is not None:
            self._cache_hits += 1
            return

        self._build_engine_with_lock()

    def _build_engine_with_lock(self) -> None:
        """Build the engine with thread-safe locking.

        Separated from _ensure_engine to avoid mypy unreachable code warning
        with double-check locking pattern.
        """
        # Acquire lock for initialization
        with self._lock:
            # Double-check inside lock (another thread may have built it)
            if self._engine is not None:
                self._cache_hits += 1
                return

            self._cache_misses += 1
            mf = get_components()

            # Build the manifest from our specs (with timing)
            start = time.perf_counter()
            self._manifest = build_pydantic_manifest(
                self._specs, default_schema=self._schema
            )
            self._manifest_build_time_ms = (time.perf_counter() - start) * 1000
            logger.debug("Manifest built in %.2fms", self._manifest_build_time_ms)

            # Record cache timestamp for TTL tracking
            self._cache_timestamp = time.time()

            # Create manifest lookup and SQL client
            lookup = mf.SemanticManifestLookup(self._manifest)
            sql_client = self._create_sql_client()

            # Create the engine
            self._engine = mf.MetricFlowEngine(
                semantic_manifest_lookup=lookup,
                sql_client=sql_client,
            )

    def _create_sql_client(self) -> Any:
        """Create a SQL client for the configured database.

        Automatically detects the database type from the connection URL
        and returns the appropriate client.

        Returns:
            A MetricFlow SQL client instance.

        Raises:
            SemanticEngineError: If the database type is not supported.
        """
        # Parse the database type from the URL
        # Formats: postgresql://, postgres://, postgresql+asyncpg://, etc.
        url_lower = self._database_url.lower()

        if url_lower.startswith(("postgresql", "postgres")):
            from pattern_stack.atoms.semantic.clients.postgres import PostgresSqlClient

            return PostgresSqlClient()

        # Add more clients here as needed:
        # elif url_lower.startswith("duckdb"):
        #     from pattern_stack.atoms.semantic.clients.duckdb import DuckDBSqlClient
        #     return DuckDBSqlClient()

        # Extract the scheme from the URL for a helpful error message
        url_parts = self._database_url.split("://")
        url_scheme = url_parts[0].split("+")[0] if url_parts else "unknown"
        raise SemanticEngineError(
            f"Unsupported database type '{url_scheme}' in URL. "
            f"Currently supported: postgresql. "
            f"Ensure URL starts with 'postgresql://' or 'postgresql+asyncpg://'"
        )

    async def query(
        self,
        query: MetricQuery,
        *,
        validate_filters: bool = True,
    ) -> MetricResult:
        """Execute a metric query.

        Args:
            query: The metric query to execute
            validate_filters: If True, validate filter references against
                known dimensions before executing (default: True)

        Returns:
            MetricResult with data and generated SQL

        Raises:
            FilterValidationError: If validate_filters=True and filters
                reference unknown dimensions
        """
        self._ensure_engine()
        assert self._engine is not None  # Set by _ensure_engine
        mf = get_components()

        # Validate and convert filters to structured MetricFlow objects
        where_constraints = self._validate_and_build_filters(
            query.filters,
            query.metrics,
            strict=validate_filters,
        )

        request = mf.MetricFlowQueryRequest.create_with_random_request_id(
            metric_names=query.metrics,
            group_by_names=query.group_by,
            where_constraints=where_constraints,
            time_constraint_start=query.time_start,
            time_constraint_end=query.time_end,
            order_by_names=query.order_by,
            limit=query.limit,
        )

        result = self._engine.query(request)
        return self._convert_query_result(result)

    @staticmethod
    def _convert_query_result(result: Any) -> MetricResult:
        """Convert MetricFlow query result to our MetricResult type."""
        data: list[dict[str, Any]] = []
        columns: list[str] = []

        if result.result_df is not None:
            columns = list(result.result_df.column_names)
            for row in result.result_df.rows:
                data.append(dict(zip(columns, row)))

        return MetricResult(
            data=data,
            sql=result.sql,
            columns=columns,
            row_count=len(data),
        )

    def explain(
        self,
        query: MetricQuery,
        *,
        validate_filters: bool = True,
    ) -> str:
        """Get the SQL that would be executed for a query.

        Args:
            query: The metric query to explain
            validate_filters: If True, validate filter references against
                known dimensions before generating SQL (default: True)

        Returns:
            Generated SQL string

        Raises:
            FilterValidationError: If validate_filters=True and filters
                reference unknown dimensions
        """
        self._ensure_engine()
        assert self._engine is not None  # Set by _ensure_engine
        mf = get_components()

        # Validate and convert filters to structured MetricFlow objects
        where_constraints = self._validate_and_build_filters(
            query.filters,
            query.metrics,
            strict=validate_filters,
        )

        request = mf.MetricFlowQueryRequest.create_with_random_request_id(
            metric_names=query.metrics,
            group_by_names=query.group_by,
            where_constraints=where_constraints,
            time_constraint_start=query.time_start,
            time_constraint_end=query.time_end,
            order_by_names=query.order_by,
            limit=query.limit,
        )

        result = self._engine.explain(request)
        return str(result.sql_statement.sql)

    def list_metrics(self) -> list[MetricDefinition]:
        """List all available metrics.

        Returns:
            List of metric definitions with metadata
        """
        self._ensure_engine()
        assert self._engine is not None  # Set by _ensure_engine

        metrics = self._engine.list_metrics()
        return [
            MetricDefinition(
                name=m.name,
                description=m.description,
                type=m.type.value if hasattr(m.type, "value") else str(m.type),
                dimensions=[d.name for d in m.dimensions] if m.dimensions else [],
            )
            for m in metrics
        ]

    def list_dimensions(
        self, metric_names: list[str] | None = None
    ) -> list[DimensionDefinition]:
        """List dimensions, optionally filtered by metrics.

        Args:
            metric_names: Optional list of metrics to filter dimensions by

        Returns:
            List of dimension definitions
        """
        self._ensure_engine()
        assert self._engine is not None  # Set by _ensure_engine

        if metric_names:
            dimensions = self._engine.simple_dimensions_for_metrics(metric_names)
        else:
            dimensions = self._engine.list_dimensions()

        return [
            DimensionDefinition(
                name=d.name,
                description=d.description,
                type=d.type.value if hasattr(d.type, "value") else str(d.type),
                entity_path=list(d.entity_links) if d.entity_links else [],
            )
            for d in dimensions
        ]

    def get_valid_dimension_names(
        self, metric_names: list[str] | None = None
    ) -> set[str]:
        """Get the set of valid dimension names for filter validation.

        Returns dimension names in multiple formats to support various
        filter syntaxes:
        - Simple name: "status"
        - Entity path: "customer__region"
        - Full qualified: "order__customer__region"

        Args:
            metric_names: Optional list of metrics to filter dimensions by

        Returns:
            Set of valid dimension name strings
        """
        dimensions = self.list_dimensions(metric_names)
        valid_names: set[str] = set()

        for dim in dimensions:
            # Add the dimension name itself
            valid_names.add(dim.name)

            # Add entity-qualified versions
            if dim.entity_path:
                # Build progressively qualified names
                # e.g., ["order", "customer"] + "region" -> "customer__region", "order__customer__region"
                path_parts = list(dim.entity_path)
                for i in range(len(path_parts)):
                    prefix = "__".join(path_parts[i:])
                    valid_names.add(f"{prefix}__{dim.name}")

        return valid_names

    def _validate_and_build_filters(
        self,
        filters: list[str] | None,
        metric_names: list[str],
        *,
        strict: bool = True,
    ) -> Any | None:
        """Validate filter references and build MetricFlow filter objects.

        Args:
            filters: List of SQL-style filter expressions
            metric_names: Metrics being queried (for dimension validation)
            strict: If True, raise on invalid references

        Returns:
            PydanticWhereFilterIntersection or None

        Raises:
            FilterValidationError: If filters reference unknown dimensions
        """
        if not filters:
            return None

        # Get valid dimensions for these metrics
        valid_dims = self.get_valid_dimension_names(metric_names)

        # Validate filter references
        validate_filter_references(filters, valid_dims, strict=strict)

        # Build structured filter objects
        return build_where_constraints(filters)


# Re-export availability functions for backward compatibility
def is_metricflow_available() -> bool:
    """Check if MetricFlow is available for use."""
    return is_available()


def get_metricflow_import_error() -> str | None:
    """Get the import error if MetricFlow is not available."""
    return get_import_error()


# Re-export error classes for convenience
__all__ = [
    "FilterValidationError",
    "MetricFlowNotAvailableError",
    "SemanticEngine",
    "SemanticEngineError",
    "get_metricflow_import_error",
    "is_metricflow_available",
]
