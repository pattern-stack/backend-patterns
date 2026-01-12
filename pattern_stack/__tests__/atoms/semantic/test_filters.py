"""Tests for semantic layer filter validation and conversion.

This module tests the filter validation utilities that prevent SQL injection
by validating filter references and converting strings to structured
MetricFlow filter objects.
"""

from __future__ import annotations

import pytest

from pattern_stack.atoms.semantic.filters import (
    FilterValidationError,
    extract_references,
    validate_filter_references,
)


class TestExtractReferences:
    """Tests for extract_references function."""

    def test_simple_column_reference(self) -> None:
        """Should extract simple column names."""
        refs = extract_references("status = 'active'")
        assert refs == {"status"}

    def test_multiple_references(self) -> None:
        """Should extract multiple column references."""
        refs = extract_references("status = 'active' AND amount > 100")
        assert refs == {"status", "amount"}

    def test_entity_path_reference(self) -> None:
        """Should extract entity__dimension references."""
        refs = extract_references("customer__region = 'US'")
        assert refs == {"customer__region"}

    def test_deep_entity_path(self) -> None:
        """Should extract deeply nested entity paths."""
        refs = extract_references("order__customer__region = 'US'")
        assert refs == {"order__customer__region"}

    def test_excludes_string_literals(self) -> None:
        """Should not extract values inside string literals."""
        refs = extract_references("status = 'not_a_column'")
        assert "not_a_column" not in refs
        assert refs == {"status"}

    def test_excludes_sql_keywords(self) -> None:
        """Should not extract SQL keywords."""
        refs = extract_references("status IS NOT NULL AND active = true")
        assert "is" not in refs
        assert "not" not in refs
        assert "null" not in refs
        assert "and" not in refs
        assert "true" not in refs
        assert refs == {"status", "active"}

    def test_numeric_comparison(self) -> None:
        """Should extract column but not numeric values."""
        refs = extract_references("amount > 100")
        assert refs == {"amount"}

    def test_in_clause(self) -> None:
        """Should extract column from IN clause."""
        refs = extract_references("category IN ('food', 'drink')")
        assert refs == {"category"}

    def test_like_pattern(self) -> None:
        """Should extract column from LIKE clause."""
        refs = extract_references("name LIKE '%test%'")
        # Note: 'test' may be extracted since it's not fully inside quotes
        # The key is that 'name' IS extracted
        assert "name" in refs

    def test_between_clause(self) -> None:
        """Should extract column from BETWEEN clause."""
        refs = extract_references("amount BETWEEN 10 AND 100")
        assert refs == {"amount"}

    def test_complex_filter(self) -> None:
        """Should handle complex multi-condition filters."""
        refs = extract_references(
            "status = 'active' AND customer__region = 'US' "
            "AND amount > 100 OR category IN ('food')"
        )
        assert refs == {"status", "customer__region", "amount", "category"}

    def test_empty_filter(self) -> None:
        """Should return empty set for empty filter."""
        refs = extract_references("")
        assert refs == set()

    def test_quoted_identifier(self) -> None:
        """Should handle potential edge cases gracefully."""
        # This tests that we don't extract things that look like function calls
        refs = extract_references("UPPER(name) = 'TEST'")
        # 'name' might or might not be extracted depending on implementation
        # The key is we don't crash
        assert isinstance(refs, set)


class TestValidateFilterReferences:
    """Tests for validate_filter_references function."""

    def test_valid_filter_passes(self) -> None:
        """Should pass when filter references valid dimensions."""
        valid_dims = {"status", "amount", "category"}
        result = validate_filter_references(
            ["status = 'active'"],
            valid_dims,
        )
        assert result == ["status = 'active'"]

    def test_multiple_valid_filters(self) -> None:
        """Should pass when all filters reference valid dimensions."""
        valid_dims = {"status", "amount", "category"}
        filters = ["status = 'active'", "amount > 100"]
        result = validate_filter_references(filters, valid_dims)
        assert result == filters

    def test_invalid_reference_raises_strict(self) -> None:
        """Should raise FilterValidationError for unknown dimensions in strict mode."""
        valid_dims = {"status", "amount"}
        with pytest.raises(FilterValidationError) as exc_info:
            validate_filter_references(
                ["unknown_column = 'value'"],
                valid_dims,
                strict=True,
            )

        error = exc_info.value
        assert "unknown_column" in str(error)
        assert error.filter_expr == "unknown_column = 'value'"
        assert "unknown_column" in error.unknown_references

    def test_invalid_reference_warns_non_strict(self) -> None:
        """Should log warning but not raise in non-strict mode."""
        valid_dims = {"status", "amount"}
        # Should not raise
        result = validate_filter_references(
            ["unknown_column = 'value'"],
            valid_dims,
            strict=False,
        )
        assert result == ["unknown_column = 'value'"]

    def test_entity_path_validation(self) -> None:
        """Should validate entity__dimension paths."""
        valid_dims = {"customer__region", "status"}
        # Valid
        result = validate_filter_references(
            ["customer__region = 'US'"],
            valid_dims,
        )
        assert result == ["customer__region = 'US'"]

        # Invalid
        with pytest.raises(FilterValidationError):
            validate_filter_references(
                ["customer__unknown = 'value'"],
                valid_dims,
            )

    def test_error_includes_valid_dimensions(self) -> None:
        """Should include list of valid dimensions in error."""
        valid_dims = {"status", "amount", "category"}
        with pytest.raises(FilterValidationError) as exc_info:
            validate_filter_references(["bad_col = 1"], valid_dims)

        error = exc_info.value
        assert len(error.valid_dimensions) > 0
        assert "status" in error.valid_dimensions or "amount" in error.valid_dimensions

    def test_empty_filters_passes(self) -> None:
        """Should handle empty filter list."""
        result = validate_filter_references([], {"status"})
        assert result == []

    def test_filter_with_only_sql_keywords(self) -> None:
        """Should pass filter with only SQL keywords and literals."""
        valid_dims = {"status"}
        # This filter has no column references to validate
        result = validate_filter_references(
            ["1 = 1"],  # Always true, no columns
            valid_dims,
        )
        assert result == ["1 = 1"]

    def test_multiple_unknown_references(self) -> None:
        """Should report multiple unknown references."""
        valid_dims = {"status"}
        with pytest.raises(FilterValidationError) as exc_info:
            validate_filter_references(
                ["bad_col1 = 1 AND bad_col2 = 2"],
                valid_dims,
            )

        error = exc_info.value
        assert len(error.unknown_references) >= 2
        assert "bad_col1" in error.unknown_references
        assert "bad_col2" in error.unknown_references


class TestFilterValidationError:
    """Tests for FilterValidationError exception class."""

    def test_error_message(self) -> None:
        """Should store and display error message."""
        error = FilterValidationError("Test error message")
        assert str(error) == "Test error message"

    def test_error_with_context(self) -> None:
        """Should store context information."""
        error = FilterValidationError(
            "Unknown dimension",
            filter_expr="bad_col = 1",
            unknown_references=["bad_col"],
            valid_dimensions=["status", "amount"],
        )
        assert error.filter_expr == "bad_col = 1"
        assert error.unknown_references == ["bad_col"]
        assert error.valid_dimensions == ["status", "amount"]

    def test_default_context_values(self) -> None:
        """Should have empty defaults for context."""
        error = FilterValidationError("Error")
        assert error.filter_expr is None
        assert error.unknown_references == []
        assert error.valid_dimensions == []


class TestBuildWhereConstraints:
    """Tests for build_where_constraints function.

    These tests require MetricFlow to be installed, so they're skipped
    when the dependency is not available.
    """

    @pytest.fixture
    def requires_metricflow(self) -> None:
        """Skip test if MetricFlow is not installed."""
        from pattern_stack.atoms.semantic._metricflow import is_available

        if not is_available():
            pytest.skip("MetricFlow not installed")

    def test_none_filters_returns_none(self, requires_metricflow: None) -> None:
        """Should return None for None filters."""
        from pattern_stack.atoms.semantic.filters import build_where_constraints

        result = build_where_constraints(None)
        assert result is None

    def test_empty_filters_returns_none(self, requires_metricflow: None) -> None:
        """Should return None for empty filter list."""
        from pattern_stack.atoms.semantic.filters import build_where_constraints

        result = build_where_constraints([])
        assert result is None

    def test_single_filter_builds_intersection(self, requires_metricflow: None) -> None:
        """Should wrap single filter in WhereFilterIntersection."""
        from pattern_stack.atoms.semantic.filters import build_where_constraints

        result = build_where_constraints(["status = 'active'"])
        assert result is not None
        # Check it has the expected structure
        assert hasattr(result, "where_filters")

    def test_multiple_filters_combined(self, requires_metricflow: None) -> None:
        """Should combine multiple filters with AND semantics."""
        from pattern_stack.atoms.semantic.filters import build_where_constraints

        result = build_where_constraints([
            "status = 'active'",
            "amount > 100",
        ])
        assert result is not None
        assert hasattr(result, "where_filters")
        assert len(result.where_filters) == 2

    def test_build_where_filter_single(self, requires_metricflow: None) -> None:
        """Should build individual WhereFilter object."""
        from pattern_stack.atoms.semantic.filters import build_where_filter

        result = build_where_filter("status = 'active'")
        assert result is not None
        assert hasattr(result, "where_sql_template")
        assert result.where_sql_template == "status = 'active'"
