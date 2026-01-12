"""Filter validation and conversion for the semantic layer.

This module provides safe filter handling by:
1. Validating filter expressions reference valid dimensions
2. Converting string filters to MetricFlow's PydanticWhereFilter objects
3. Preventing SQL injection by using MetricFlow's structured filter API

Usage:
    from pattern_stack.atoms.semantic.filters import (
        build_where_constraints,
        validate_filter_references,
        FilterValidationError,
    )

    # Validate filters reference valid dimensions
    valid_dims = {"status", "category", "created_at"}
    validate_filter_references(["status = 'active'"], valid_dims)

    # Build MetricFlow filter objects
    constraints = build_where_constraints(["status = 'active'"])
"""

from __future__ import annotations

import logging
import re
from typing import Any

from pattern_stack.atoms.semantic._metricflow import get_components, is_available

logger = logging.getLogger(__name__)


class FilterValidationError(Exception):
    """Raised when a filter expression is invalid or references unknown dimensions."""

    def __init__(
        self,
        message: str,
        *,
        filter_expr: str | None = None,
        unknown_references: list[str] | None = None,
        valid_dimensions: list[str] | None = None,
    ) -> None:
        """Initialize the error with context.

        Args:
            message: Human-readable error message
            filter_expr: The filter expression that caused the error
            unknown_references: List of unknown dimension/column references
            valid_dimensions: List of valid dimensions for helpful error messages
        """
        super().__init__(message)
        self.filter_expr = filter_expr
        self.unknown_references = unknown_references or []
        self.valid_dimensions = valid_dimensions or []


# Pattern to extract potential column/dimension references from filter expressions
# Matches: column_name, entity__dimension, "quoted_name", etc.
# Does NOT match: string literals like 'value', numbers, operators
_REFERENCE_PATTERN = re.compile(
    r"""
    (?<!['"@])          # Not preceded by quote or @ (to avoid matching string literals)
    \b                  # Word boundary
    ([a-zA-Z_]          # Start with letter or underscore
    [a-zA-Z0-9_]*       # Followed by alphanumeric or underscore
    (?:__[a-zA-Z0-9_]+)*)  # Optional dunder notation for entity paths
    \b                  # Word boundary
    (?!['"(])           # Not followed by quote or opening paren (to avoid functions)
    """,
    re.VERBOSE,
)

# SQL keywords and operators that should NOT be treated as column references
_SQL_KEYWORDS = frozenset(
    {
        "and",
        "or",
        "not",
        "in",
        "is",
        "null",
        "true",
        "false",
        "like",
        "ilike",
        "between",
        "exists",
        "case",
        "when",
        "then",
        "else",
        "end",
        "as",
        "asc",
        "desc",
        "select",
        "from",
        "where",
        "order",
        "by",
        "group",
        "having",
        "limit",
        "offset",
    }
)


def extract_references(filter_expr: str) -> set[str]:
    """Extract potential column/dimension references from a filter expression.

    This uses regex to find identifiers that look like column references,
    excluding SQL keywords and string literals.

    Args:
        filter_expr: SQL-style filter expression

    Returns:
        Set of potential column/dimension references

    Example:
        >>> extract_references("status = 'active' AND amount > 100")
        {'status', 'amount'}
        >>> extract_references("customer__region = 'US'")
        {'customer__region'}
    """
    matches = _REFERENCE_PATTERN.findall(filter_expr)
    # Filter out SQL keywords (case-insensitive)
    return {m for m in matches if m.lower() not in _SQL_KEYWORDS}


def validate_filter_references(
    filters: list[str],
    valid_dimensions: set[str],
    *,
    strict: bool = True,
) -> list[str]:
    """Validate that filter expressions only reference valid dimensions.

    Args:
        filters: List of SQL-style filter expressions
        valid_dimensions: Set of valid dimension names (including entity__dimension format)
        strict: If True, raise on unknown references. If False, log warning and continue.

    Returns:
        List of validated filter expressions (same as input if all valid)

    Raises:
        FilterValidationError: If strict=True and filters reference unknown dimensions

    Example:
        >>> valid = {"status", "category", "customer__region"}
        >>> validate_filter_references(["status = 'active'"], valid)
        ["status = 'active'"]
        >>> validate_filter_references(["unknown_col = 1"], valid)
        FilterValidationError: Filter references unknown dimension: 'unknown_col'
    """
    all_unknown: list[str] = []

    for filter_expr in filters:
        references = extract_references(filter_expr)
        unknown = references - valid_dimensions

        if unknown:
            all_unknown.extend(unknown)
            if strict:
                # Build a helpful error message
                unknown_list = sorted(unknown)
                valid_list = sorted(valid_dimensions)[:10]  # Show first 10
                more = len(valid_dimensions) - 10 if len(valid_dimensions) > 10 else 0

                msg = (
                    f"Filter references unknown dimension(s): {unknown_list}. "
                    f"Valid dimensions: {valid_list}"
                )
                if more > 0:
                    msg += f" (and {more} more)"

                raise FilterValidationError(
                    msg,
                    filter_expr=filter_expr,
                    unknown_references=unknown_list,
                    valid_dimensions=list(valid_dimensions),
                )
            logger.warning(
                "Filter '%s' references unknown dimensions: %s",
                filter_expr,
                sorted(unknown),
            )

    return filters


def build_where_filter(filter_expr: str) -> Any:
    """Convert a string filter expression to a PydanticWhereFilter.

    MetricFlow uses PydanticWhereFilter objects for type-safe filter handling.
    This function wraps a SQL-style filter string in the appropriate object.

    Args:
        filter_expr: SQL-style filter expression (e.g., "status = 'active'")

    Returns:
        PydanticWhereFilter object

    Raises:
        RuntimeError: If MetricFlow is not available
    """
    if not is_available():
        raise RuntimeError(
            "MetricFlow is not available. Cannot build filter objects. "
            "Install with: pip install 'pattern-stack[semantic]'"
        )

    mf = get_components()
    return mf.PydanticWhereFilter(where_sql_template=filter_expr)


def build_where_constraints(
    filters: list[str] | None,
) -> Any | None:
    """Convert a list of filter strings to MetricFlow's where constraints format.

    MetricFlow expects where_constraints as a PydanticWhereFilterIntersection
    containing multiple PydanticWhereFilter objects (combined with AND).

    Args:
        filters: List of SQL-style filter expressions, or None

    Returns:
        PydanticWhereFilterIntersection if filters provided, None otherwise

    Raises:
        RuntimeError: If MetricFlow is not available

    Example:
        >>> constraints = build_where_constraints(["status = 'active'", "amount > 100"])
        >>> # Returns PydanticWhereFilterIntersection with both filters
    """
    if not filters:
        return None

    if not is_available():
        raise RuntimeError(
            "MetricFlow is not available. Cannot build filter objects. "
            "Install with: pip install 'pattern-stack[semantic]'"
        )

    mf = get_components()

    # Build individual WhereFilter objects
    where_filters = [
        mf.PydanticWhereFilter(where_sql_template=f) for f in filters
    ]

    # Wrap in WhereFilterIntersection (AND semantics)
    return mf.PydanticWhereFilterIntersection(where_filters=where_filters)


__all__ = [
    "FilterValidationError",
    "build_where_constraints",
    "build_where_filter",
    "extract_references",
    "validate_filter_references",
]
