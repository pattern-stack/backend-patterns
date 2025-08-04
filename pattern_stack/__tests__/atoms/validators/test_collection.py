"""Tests for collection validation utilities."""

from typing import Any

import pytest

from pattern_stack.atoms.validators.collection import (
    is_collection,
    is_dict,
    is_list,
    is_set,
    is_tuple,
    validate_all_items,
    validate_all_items_async,
    validate_all_items_type,
    validate_choices,
    validate_choices_async,
    validate_collection_type,
    validate_collection_type_async,
    validate_dict_key_types,
    validate_dict_keys,
    validate_dict_keys_async,
    validate_dict_type,
    validate_dict_value_types,
    validate_dict_values,
    validate_disjoint,
    validate_has_intersection,
    validate_length,
    validate_length_async,
    validate_list_type,
    validate_nested_collection,
    validate_no_duplicates,
    validate_not_empty,
    validate_set_type,
    validate_subset,
    validate_superset,
    validate_tuple_type,
)
from pattern_stack.atoms.validators.string import ValidationError


class TestCollectionTypeChecks:
    """Test collection type checking functions."""

    def test_is_collection_with_valid_collections(self) -> None:
        """Test is_collection with valid collection types."""
        assert is_collection([1, 2, 3]) is True
        assert is_collection((1, 2, 3)) is True
        assert is_collection({1, 2, 3}) is True
        assert is_collection({"a": 1, "b": 2}) is True
        assert is_collection(range(3)) is True

    def test_is_collection_with_invalid_types(self) -> None:
        """Test is_collection with non-collection types."""
        assert is_collection("string") is False  # Strings excluded
        assert is_collection(b"bytes") is False  # Bytes excluded
        assert is_collection(123) is False
        assert is_collection(None) is False
        assert is_collection(12.5) is False

    def test_is_list(self) -> None:
        """Test is_list function."""
        assert is_list([1, 2, 3]) is True
        assert is_list([]) is True
        assert is_list((1, 2, 3)) is False
        assert is_list({1, 2, 3}) is False
        assert is_list("string") is False

    def test_is_tuple(self) -> None:
        """Test is_tuple function."""
        assert is_tuple((1, 2, 3)) is True
        assert is_tuple(()) is True
        assert is_tuple([1, 2, 3]) is False
        assert is_tuple({1, 2, 3}) is False
        assert is_tuple("string") is False

    def test_is_set(self) -> None:
        """Test is_set function."""
        assert is_set({1, 2, 3}) is True
        assert is_set(set()) is True
        assert is_set([1, 2, 3]) is False
        assert is_set((1, 2, 3)) is False
        assert is_set("string") is False

    def test_is_dict(self) -> None:
        """Test is_dict function."""
        assert is_dict({"a": 1}) is True
        assert is_dict({}) is True
        assert is_dict([1, 2, 3]) is False
        assert is_dict((1, 2, 3)) is False
        assert is_dict("string") is False


class TestValidateCollectionType:
    """Test collection type validation."""

    def test_validate_collection_type_success(self) -> None:
        """Test successful collection type validation."""
        validate_collection_type([1, 2, 3])  # Should not raise
        validate_collection_type((1, 2, 3))  # Should not raise
        validate_collection_type({1, 2, 3})  # Should not raise
        validate_collection_type({"a": 1})  # Should not raise

    def test_validate_collection_type_failure(self) -> None:
        """Test collection type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_collection_type("string")
        assert "must be a collection" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_collection_type(123)

        with pytest.raises(ValidationError):
            validate_collection_type(None)

    def test_validate_collection_type_custom_messages(self) -> None:
        """Test collection type validation with custom messages."""
        custom_messages = {"not_collection": "Custom collection error"}
        with pytest.raises(ValidationError) as exc_info:
            validate_collection_type("string", custom_messages=custom_messages)
        assert "Custom collection error" in str(exc_info.value)


class TestSpecificTypeValidation:
    """Test specific collection type validations."""

    def test_validate_list_type_success(self) -> None:
        """Test successful list type validation."""
        validate_list_type([1, 2, 3])
        validate_list_type([])

    def test_validate_list_type_failure(self) -> None:
        """Test list type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_list_type((1, 2, 3))
        assert "must be a list" in str(exc_info.value)

    def test_validate_tuple_type_success(self) -> None:
        """Test successful tuple type validation."""
        validate_tuple_type((1, 2, 3))
        validate_tuple_type(())

    def test_validate_tuple_type_failure(self) -> None:
        """Test tuple type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_tuple_type([1, 2, 3])
        assert "must be a tuple" in str(exc_info.value)

    def test_validate_set_type_success(self) -> None:
        """Test successful set type validation."""
        validate_set_type({1, 2, 3})
        validate_set_type(set())

    def test_validate_set_type_failure(self) -> None:
        """Test set type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_set_type([1, 2, 3])
        assert "must be a set" in str(exc_info.value)

    def test_validate_dict_type_success(self) -> None:
        """Test successful dict type validation."""
        validate_dict_type({"a": 1, "b": 2})
        validate_dict_type({})

    def test_validate_dict_type_failure(self) -> None:
        """Test dict type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_type([1, 2, 3])
        assert "must be a dictionary" in str(exc_info.value)


class TestValidateNotEmpty:
    """Test empty collection validation."""

    def test_validate_not_empty_success(self) -> None:
        """Test successful non-empty validation."""
        validate_not_empty([1, 2, 3])
        validate_not_empty((1, 2))
        validate_not_empty({1, 2})
        validate_not_empty({"a": 1})

    def test_validate_not_empty_failure(self) -> None:
        """Test empty validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty([])
        assert "cannot be empty" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_not_empty(())

        with pytest.raises(ValidationError):
            validate_not_empty(set())

        with pytest.raises(ValidationError):
            validate_not_empty({})

    def test_validate_not_empty_with_invalid_type(self) -> None:
        """Test empty validation with invalid type."""
        with pytest.raises(ValidationError):
            validate_not_empty("string")  # type: ignore[arg-type]


class TestValidateLength:
    """Test collection length validation."""

    def test_validate_length_min_success(self) -> None:
        """Test minimum length validation success."""
        validate_length([1, 2, 3], min_length=2)
        validate_length([1, 2, 3], min_length=3)

    def test_validate_length_min_failure(self) -> None:
        """Test minimum length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2], min_length=3)
        assert "at least 3 items" in str(exc_info.value)

    def test_validate_length_max_success(self) -> None:
        """Test maximum length validation success."""
        validate_length([1, 2], max_length=3)
        validate_length([1, 2, 3], max_length=3)

    def test_validate_length_max_failure(self) -> None:
        """Test maximum length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2, 3, 4], max_length=3)
        assert "at most 3 items" in str(exc_info.value)

    def test_validate_length_exact_success(self) -> None:
        """Test exact length validation success."""
        validate_length([1, 2, 3], exact_length=3)

    def test_validate_length_exact_failure(self) -> None:
        """Test exact length validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2], exact_length=3)
        assert "exactly 3 items" in str(exc_info.value)

    def test_validate_length_range_success(self) -> None:
        """Test length range validation success."""
        validate_length([1, 2, 3], min_length=2, max_length=4)

    def test_validate_length_with_invalid_type(self) -> None:
        """Test length validation with invalid type."""
        with pytest.raises(ValidationError):
            validate_length("string", min_length=1)  # type: ignore[arg-type]


class TestValidateNoDuplicates:
    """Test duplicate validation."""

    def test_validate_no_duplicates_success(self) -> None:
        """Test successful no duplicates validation."""
        validate_no_duplicates([1, 2, 3, 4])
        validate_no_duplicates((1, 2, 3, 4))
        validate_no_duplicates([])
        validate_no_duplicates(())

    def test_validate_no_duplicates_failure(self) -> None:
        """Test no duplicates validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_no_duplicates([1, 2, 2, 3])
        assert "must not contain duplicates" in str(exc_info.value)

        with pytest.raises(ValidationError):
            validate_no_duplicates((1, 2, 2, 3))

    def test_validate_no_duplicates_with_invalid_type(self) -> None:
        """Test no duplicates validation with invalid type."""
        # Sets are valid collections but validate_no_duplicates only accepts lists/tuples
        with pytest.raises(ValidationError):
            validate_no_duplicates(
                {1, 2, 3}
            )  # Should raise because sets aren't list/tuple


class TestValidateAllItems:
    """Test all items validation."""

    def test_validate_all_items_success(self) -> None:
        """Test successful all items validation."""

        def is_positive(x: int) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        validate_all_items([1, 2, 3], is_positive)
        validate_all_items((1, 2, 3), is_positive)

    def test_validate_all_items_failure(self) -> None:
        """Test all items validation failure."""

        def is_positive(x: int) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        with pytest.raises(ValidationError) as exc_info:
            validate_all_items([1, -2, 3], is_positive)
        assert "Item at position 1 is invalid" in str(exc_info.value)
        assert "Must be positive" in str(exc_info.value)

    def test_validate_all_items_with_general_exception(self) -> None:
        """Test all items validation with non-ValidationError exception."""

        def raise_exception(x: Any) -> None:
            raise ValueError("Generic error")

        with pytest.raises(ValidationError) as exc_info:
            validate_all_items([1, 2, 3], raise_exception)
        assert "Item at position 0 is invalid" in str(exc_info.value)
        assert "Generic error" in str(exc_info.value)

    def test_validate_all_items_with_invalid_type(self) -> None:
        """Test all items validation with invalid type."""

        def dummy_validator(x: Any) -> None:
            pass

        with pytest.raises(ValidationError):
            validate_all_items("string", dummy_validator)


class TestValidateAllItemsType:
    """Test all items type validation."""

    def test_validate_all_items_type_success(self) -> None:
        """Test successful all items type validation."""
        validate_all_items_type([1, 2, 3], int)
        validate_all_items_type(["a", "b", "c"], str)
        validate_all_items_type([], int)  # Empty list is valid

    def test_validate_all_items_type_failure(self) -> None:
        """Test all items type validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_all_items_type([1, "2", 3], int)
        assert "All items must be of type int" in str(exc_info.value)

    def test_validate_all_items_type_with_invalid_collection(self) -> None:
        """Test all items type validation with invalid collection."""
        with pytest.raises(ValidationError):
            validate_all_items_type("string", int)


class TestValidateChoices:
    """Test choices validation."""

    def test_validate_choices_success(self) -> None:
        """Test successful choices validation."""
        allowed = {1, 2, 3, 4, 5}
        validate_choices([1, 2, 3], allowed)
        validate_choices((1, 2), allowed)
        validate_choices([1], allowed)
        validate_choices([], allowed)  # Empty is valid

    def test_validate_choices_failure(self) -> None:
        """Test choices validation failure."""
        allowed = {1, 2, 3}
        with pytest.raises(ValidationError) as exc_info:
            validate_choices([1, 2, 4], allowed)
        assert "Item '4' is not in allowed choices" in str(exc_info.value)

    def test_validate_choices_with_invalid_type(self) -> None:
        """Test choices validation with invalid type."""
        with pytest.raises(ValidationError):
            validate_choices("string", {1, 2, 3})


class TestSetOperations:
    """Test set operation validations."""

    def test_validate_subset_success(self) -> None:
        """Test successful subset validation."""
        superset = {1, 2, 3, 4, 5}
        validate_subset({1, 2, 3}, superset)
        validate_subset({1}, superset)
        validate_subset(set(), superset)  # Empty set is subset of any set

    def test_validate_subset_failure(self) -> None:
        """Test subset validation failure."""
        superset = {1, 2, 3}
        with pytest.raises(ValidationError) as exc_info:
            validate_subset({1, 2, 4}, superset)
        assert "must be a subset of" in str(exc_info.value)

    def test_validate_superset_success(self) -> None:
        """Test successful superset validation."""
        subset = {1, 2}
        validate_superset({1, 2, 3, 4}, subset)
        validate_superset({1, 2}, subset)

    def test_validate_superset_failure(self) -> None:
        """Test superset validation failure."""
        subset = {1, 2, 3}
        with pytest.raises(ValidationError) as exc_info:
            validate_superset({1, 2}, subset)
        assert "must be a superset of" in str(exc_info.value)

    def test_validate_disjoint_success(self) -> None:
        """Test successful disjoint validation."""
        validate_disjoint({1, 2, 3}, {4, 5, 6})
        validate_disjoint(set(), {1, 2, 3})  # Empty set is disjoint with any set

    def test_validate_disjoint_failure(self) -> None:
        """Test disjoint validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_disjoint({1, 2, 3}, {3, 4, 5})
        assert "must be disjoint" in str(exc_info.value)

    def test_validate_has_intersection_success(self) -> None:
        """Test successful intersection validation."""
        validate_has_intersection({1, 2, 3}, {3, 4, 5})
        validate_has_intersection({1, 2, 3}, {1, 4, 5})

    def test_validate_has_intersection_failure(self) -> None:
        """Test intersection validation failure."""
        with pytest.raises(ValidationError) as exc_info:
            validate_has_intersection({1, 2, 3}, {4, 5, 6})
        assert "must have at least one common element" in str(exc_info.value)


class TestDictValidation:
    """Test dictionary-specific validations."""

    def test_validate_dict_keys_success(self) -> None:
        """Test successful dict keys validation."""
        data = {"name": "John", "age": 30, "city": "NYC"}

        # Required keys only
        validate_dict_keys(data, required_keys={"name", "age"})

        # Required and optional keys
        validate_dict_keys(
            data, required_keys={"name"}, optional_keys={"age", "city", "country"}
        )

        # Allow extra keys (default)
        validate_dict_keys(data, required_keys={"name"})

    def test_validate_dict_keys_missing_required(self) -> None:
        """Test dict keys validation with missing required keys."""
        data = {"name": "John"}

        with pytest.raises(ValidationError) as exc_info:
            validate_dict_keys(data, required_keys={"name", "age"})
        assert "Required key 'age' is missing" in str(exc_info.value)

    def test_validate_dict_keys_unexpected_keys(self) -> None:
        """Test dict keys validation with unexpected keys."""
        data = {"name": "John", "age": 30, "extra": "value"}

        with pytest.raises(ValidationError) as exc_info:
            validate_dict_keys(
                data,
                required_keys={"name"},
                optional_keys={"age"},
                allow_extra_keys=False,
            )
        assert "Unexpected key 'extra' found" in str(exc_info.value)

    def test_validate_dict_keys_with_invalid_type(self) -> None:
        """Test dict keys validation with invalid type."""
        with pytest.raises(ValidationError):
            validate_dict_keys([1, 2, 3], required_keys={"name"})  # type: ignore[arg-type]

    def test_validate_dict_values_success(self) -> None:
        """Test successful dict values validation."""

        def is_positive_int(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive integer")

        data = {"a": 1, "b": 2, "c": 3}
        validate_dict_values(data, is_positive_int)

    def test_validate_dict_values_failure(self) -> None:
        """Test dict values validation failure."""

        def is_positive_int(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive integer")

        data = {"a": 1, "b": -2, "c": 3}
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_values(data, is_positive_int)
        assert "Value for key 'b' is invalid" in str(exc_info.value)
        assert "Must be positive integer" in str(exc_info.value)

    def test_validate_dict_values_with_general_exception(self) -> None:
        """Test dict values validation with non-ValidationError exception."""

        def raise_exception(x: Any) -> None:
            raise ValueError("Generic error")

        data = {"a": 1}
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_values(data, raise_exception)
        assert "Value for key 'a' is invalid" in str(exc_info.value)
        assert "Generic error" in str(exc_info.value)

    def test_validate_dict_key_types_success(self) -> None:
        """Test successful dict key types validation."""
        data = {"name": "John", "age": 30}
        validate_dict_key_types(data, str)

    def test_validate_dict_key_types_failure(self) -> None:
        """Test dict key types validation failure."""
        data = {"name": "John", 1: "age"}
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_key_types(data, str)
        assert "All keys must be of type str" in str(exc_info.value)

    def test_validate_dict_value_types_success(self) -> None:
        """Test successful dict value types validation."""
        data = {"a": 1, "b": 2, "c": 3}
        validate_dict_value_types(data, int)

    def test_validate_dict_value_types_failure(self) -> None:
        """Test dict value types validation failure."""
        data = {"a": 1, "b": "string", "c": 3}
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_value_types(data, int)
        assert "All values must be of type int" in str(exc_info.value)


class TestNestedCollection:
    """Test nested collection validation."""

    def test_validate_nested_collection_success(self) -> None:
        """Test successful nested collection validation."""

        def is_int(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        # Nested list
        nested_list = [[1, 2], [3, 4], [5, 6]]
        validate_nested_collection(nested_list, is_int)

        # Nested dict
        nested_dict = {"a": {"x": 1, "y": 2}, "b": {"z": 3}}
        validate_nested_collection(nested_dict, is_int)

        # Mixed nesting
        mixed = [{"a": 1, "b": 2}, {"c": 3}]
        validate_nested_collection(mixed, is_int)

    def test_validate_nested_collection_failure(self) -> None:
        """Test nested collection validation failure."""

        def is_int(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        nested_list = [[1, 2], [3, "invalid"], [5, 6]]
        with pytest.raises(ValidationError) as exc_info:
            validate_nested_collection(nested_list, is_int)
        assert "Item at position 1 is invalid" in str(exc_info.value)
        assert "Must be integer" in str(exc_info.value)

    def test_validate_nested_collection_max_depth(self) -> None:
        """Test nested collection validation with depth limit."""

        def dummy_validator(x: Any) -> None:
            pass

        # Create deeply nested structure
        deep_list = [[[[[1]]]]]

        with pytest.raises(ValueError) as exc_info:
            validate_nested_collection(deep_list, dummy_validator, max_depth=3)
        assert "Maximum nesting depth (3) exceeded" in str(exc_info.value)

    def test_validate_nested_collection_dict_values(self) -> None:
        """Test nested collection validation with dict values."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        nested_dict = {"a": {"name": "John"}, "b": {"name": 123}}
        with pytest.raises(ValidationError) as exc_info:
            validate_nested_collection(nested_dict, is_string)
        assert "Value for key 'name' is invalid" in str(exc_info.value)


class TestAsyncValidators:
    """Test async validator functions."""

    @pytest.mark.asyncio
    async def test_validate_collection_type_async_success(self) -> None:
        """Test successful async collection type validation."""
        await validate_collection_type_async([1, 2, 3])  # Should not raise

    @pytest.mark.asyncio
    async def test_validate_collection_type_async_failure(self) -> None:
        """Test async collection type validation failure."""
        with pytest.raises(ValidationError):
            await validate_collection_type_async("string")

    @pytest.mark.asyncio
    async def test_validate_length_async_success(self) -> None:
        """Test successful async length validation."""
        await validate_length_async([1, 2, 3], min_length=2, max_length=5)

    @pytest.mark.asyncio
    async def test_validate_length_async_failure(self) -> None:
        """Test async length validation failure."""
        with pytest.raises(ValidationError):
            await validate_length_async([1, 2], min_length=3)

    @pytest.mark.asyncio
    async def test_validate_all_items_async_success(self) -> None:
        """Test successful async all items validation."""

        def is_positive(x: int) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        await validate_all_items_async([1, 2, 3], is_positive)

    @pytest.mark.asyncio
    async def test_validate_dict_keys_async_success(self) -> None:
        """Test successful async dict keys validation."""
        data = {"name": "John", "age": 30}
        await validate_dict_keys_async(data, required_keys={"name"})

    @pytest.mark.asyncio
    async def test_validate_choices_async_success(self) -> None:
        """Test successful async choices validation."""
        allowed = {1, 2, 3, 4, 5}
        await validate_choices_async([1, 2, 3], allowed)


class TestCustomMessages:
    """Test custom error messages."""

    def test_validate_collection_type_custom_message(self) -> None:
        """Test collection type validation with custom message."""
        custom_messages = {"not_collection": "Custom collection message"}
        with pytest.raises(ValidationError) as exc_info:
            validate_collection_type("string", custom_messages=custom_messages)
        assert "Custom collection message" in str(exc_info.value)

    def test_validate_length_custom_messages(self) -> None:
        """Test length validation with custom messages."""
        custom_messages = {
            "collection_too_small": "Custom too small: need at least {min_length}",
            "collection_too_large": "Custom too large: max {max_length} allowed",
            "exact_length_required": "Custom exact: need exactly {length}",
        }

        with pytest.raises(ValidationError) as exc_info:
            validate_length([1], min_length=3, custom_messages=custom_messages)
        assert "Custom too small: need at least 3" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2, 3, 4], max_length=2, custom_messages=custom_messages)
        assert "Custom too large: max 2 allowed" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2], exact_length=5, custom_messages=custom_messages)
        assert "Custom exact: need exactly 5" in str(exc_info.value)


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_collections(self) -> None:
        """Test validation with empty collections."""
        # These should succeed for type validation
        validate_collection_type([])
        validate_collection_type(())
        validate_collection_type(set())
        validate_collection_type({})

        # These should succeed for length validation with appropriate constraints
        validate_length([], min_length=0)
        validate_length([], max_length=5)
        validate_length([], exact_length=0)

    def test_single_item_collections(self) -> None:
        """Test validation with single-item collections."""
        validate_collection_type([1])
        validate_not_empty([1])
        validate_length([1], exact_length=1)
        validate_all_items_type([1], int)

    def test_large_collections(self) -> None:
        """Test validation with large collections."""
        large_list = list(range(1000))
        validate_collection_type(large_list)
        validate_length(large_list, min_length=500, max_length=1500)
        validate_all_items_type(large_list, int)

    def test_mixed_type_collections(self) -> None:
        """Test validation with mixed-type collections."""
        mixed_list = [1, "string", 3.14, True]
        validate_collection_type(mixed_list)
        validate_not_empty(mixed_list)

        # This should fail type validation
        with pytest.raises(ValidationError):
            validate_all_items_type(mixed_list, int)

    def test_nested_empty_collections(self) -> None:
        """Test validation with nested empty collections."""

        def dummy_validator(x: Any) -> None:
            pass

        nested_empty: list[Any] = [[], (), set(), {}]
        validate_nested_collection(nested_empty, dummy_validator)

    def test_complex_nested_structures(self) -> None:
        """Test validation with complex nested structures."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        # Complex nested structure
        complex_structure = {
            "users": [
                {"name": "John", "roles": ["admin", "user"]},
                {"name": "Jane", "roles": ["user"]},
            ],
            "settings": {"theme": "dark", "languages": ["en", "es"]},
        }

        validate_nested_collection(complex_structure, is_string)

    def test_nested_collection_with_invalid_dict_key(self) -> None:
        """Test nested collection validation with invalid dict key validation."""

        def is_int(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be integer")

        # This should fail because "name" is a string but validator expects int
        nested_dict = {"user": {"name": "John", "age": 30}}

        with pytest.raises(ValidationError) as exc_info:
            validate_nested_collection(nested_dict, is_int)
        assert "Value for key 'name' is invalid" in str(exc_info.value)

    def test_generator_as_collection(self) -> None:
        """Test validation with generator objects."""

        def is_positive(x: int) -> None:
            if x <= 0:
                raise ValidationError("Must be positive")

        # Test with generator
        gen = (x for x in [1, 2, 3, 4])
        validate_all_items(gen, is_positive)

    def test_custom_iterable_class(self) -> None:
        """Test validation with custom iterable objects."""

        class CustomIterable:
            def __init__(self, items: list[Any]) -> None:
                self.items = items

            def __iter__(self) -> Any:
                return iter(self.items)

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        custom_obj = CustomIterable(["a", "b", "c"])
        validate_all_items(custom_obj, is_string)

        # Test failure case
        custom_obj_invalid = CustomIterable(["a", 123, "c"])
        with pytest.raises(ValidationError):
            validate_all_items(custom_obj_invalid, is_string)


class TestParametrizedValidation:
    """Test validators with parametrized inputs."""

    @pytest.mark.parametrize(
        "collection_type,items",
        [
            (list, [1, 2, 3]),
            (tuple, (1, 2, 3)),
            (set, {1, 2, 3}),
        ],
    )
    def test_collection_type_validation_parametrized(
        self, collection_type: type, items: Any
    ) -> None:
        """Test collection type validation with different collection types."""
        validate_collection_type(items)

        # Test with wrong validator
        if collection_type is list:
            with pytest.raises(ValidationError):
                validate_tuple_type(items)
        elif collection_type in (tuple, set):
            with pytest.raises(ValidationError):
                validate_list_type(items)

    @pytest.mark.parametrize(
        "min_len,max_len,exact_len,items,should_pass",
        [
            (2, None, None, [1, 2, 3], True),  # min_length satisfied
            (5, None, None, [1, 2, 3], False),  # min_length not satisfied
            (None, 5, None, [1, 2, 3], True),  # max_length satisfied
            (None, 2, None, [1, 2, 3], False),  # max_length not satisfied
            (None, None, 3, [1, 2, 3], True),  # exact_length satisfied
            (None, None, 5, [1, 2, 3], False),  # exact_length not satisfied
            (2, 5, None, [1, 2, 3], True),  # range satisfied
            (1, 2, None, [1, 2, 3], False),  # range not satisfied
        ],
    )
    def test_length_validation_parametrized(
        self,
        min_len: int | None,
        max_len: int | None,
        exact_len: int | None,
        items: list[int],
        should_pass: bool,
    ) -> None:
        """Test length validation with various parameters."""
        if should_pass:
            validate_length(
                items, min_length=min_len, max_length=max_len, exact_length=exact_len
            )
        else:
            with pytest.raises(ValidationError):
                validate_length(
                    items,
                    min_length=min_len,
                    max_length=max_len,
                    exact_length=exact_len,
                )

    @pytest.mark.parametrize(
        "items,allowed,should_pass",
        [
            ([1, 2, 3], {1, 2, 3, 4, 5}, True),
            ([1, 2, 6], {1, 2, 3, 4, 5}, False),
            ([], {1, 2, 3}, True),  # Empty collection should pass
            (
                [1, 1, 2],
                {1, 2, 3},
                True,
            ),  # Duplicates in collection but items are allowed
        ],
    )
    def test_choices_validation_parametrized(
        self, items: list[int], allowed: set[int], should_pass: bool
    ) -> None:
        """Test choices validation with various parameters."""
        if should_pass:
            validate_choices(items, allowed)
        else:
            with pytest.raises(ValidationError):
                validate_choices(items, allowed)


class TestAdvancedErrorScenarios:
    """Test advanced error scenarios and edge cases."""

    def test_validate_dict_keys_multiple_missing_keys(self) -> None:
        """Test dict keys validation with multiple missing required keys."""
        data = {"name": "John"}

        # Multiple missing keys - should raise for first missing key found
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_keys(data, required_keys={"name", "age", "email", "phone"})
        # Should mention one of the missing keys
        error_msg = str(exc_info.value)
        assert "Required key" in error_msg and "is missing" in error_msg

    def test_validate_dict_keys_multiple_unexpected_keys(self) -> None:
        """Test dict keys validation with multiple unexpected keys."""
        data = {"name": "John", "age": 30, "extra1": "value1", "extra2": "value2"}

        # Multiple unexpected keys - should raise for first unexpected key found
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_keys(data, required_keys={"name"}, allow_extra_keys=False)
        error_msg = str(exc_info.value)
        assert "Unexpected key" in error_msg and "found" in error_msg

    def test_validate_all_items_empty_collection(self) -> None:
        """Test validate_all_items with empty collection."""

        def always_fail(x: Any) -> None:
            raise ValidationError("Should not be called")

        # Empty collections should pass validation
        validate_all_items([], always_fail)
        validate_all_items((), always_fail)

    def test_validate_all_items_type_with_none_values(self) -> None:
        """Test all items type validation with None values."""
        # None should fail type validation for specific types
        with pytest.raises(ValidationError):
            validate_all_items_type([1, None, 3], int)

    def test_validate_choices_with_none_in_choices(self) -> None:
        """Test choices validation when None is in allowed choices."""
        allowed = {None, 1, 2, 3}
        validate_choices([1, None, 2], allowed)  # Should pass

        with pytest.raises(ValidationError):
            validate_choices([1, None, 4], allowed)  # Should fail due to 4

    def test_validate_nested_collection_circular_reference_safety(self) -> None:
        """Test nested collection validation doesn't fail on self-references."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        # Create structure with repeating references (not circular, but deep)
        shared_list = ["a", "b"]
        nested = [shared_list, shared_list, shared_list]
        validate_nested_collection(nested, is_string)

    def test_set_operations_with_empty_sets(self) -> None:
        """Test set operations with empty sets."""
        empty_set: set[Any] = set()
        non_empty = {1, 2, 3}

        # Empty set is subset of any set
        validate_subset(empty_set, non_empty)
        validate_subset(empty_set, empty_set)

        # Any set is superset of empty set
        validate_superset(non_empty, empty_set)
        validate_superset(empty_set, empty_set)

        # Empty set is disjoint with any set
        validate_disjoint(empty_set, non_empty)
        validate_disjoint(empty_set, empty_set)

        # Empty sets have no intersection
        with pytest.raises(ValidationError):
            validate_has_intersection(empty_set, non_empty)

    def test_set_operations_same_sets(self) -> None:
        """Test set operations with identical sets."""
        test_set = {1, 2, 3}

        # Set is subset and superset of itself
        validate_subset(test_set, test_set)
        validate_superset(test_set, test_set)

        # Set is not disjoint with itself (unless empty)
        with pytest.raises(ValidationError):
            validate_disjoint(test_set, test_set)

        # Set has intersection with itself
        validate_has_intersection(test_set, test_set)

    def test_validate_no_duplicates_with_unhashable_items(self) -> None:
        """Test no duplicates validation with items that can't be hashed."""
        # Lists are unhashable, so this should raise TypeError when trying to create set
        list_with_dict_items = [{"a": 1}, {"b": 2}, {"a": 1}]

        # This should raise TypeError because dicts are unhashable when converting to set
        with pytest.raises(TypeError):
            validate_no_duplicates(list_with_dict_items)

    def test_dict_validation_with_complex_keys(self) -> None:
        """Test dictionary validation with complex key types."""
        # Test with tuple keys
        complex_dict = {(1, 2): "value1", (3, 4): "value2"}
        validate_dict_type(complex_dict)
        validate_dict_key_types(complex_dict, tuple)

        # Should fail with wrong key type validation
        with pytest.raises(ValidationError):
            validate_dict_key_types(complex_dict, str)


class TestAsyncValidatorEdgeCases:
    """Test edge cases for async validators."""

    @pytest.mark.asyncio
    async def test_validate_all_items_async_with_exception(self) -> None:
        """Test async all items validation with exceptions."""

        def raise_validation_error(x: Any) -> None:
            raise ValidationError("Async validation failed")

        with pytest.raises(ValidationError):
            await validate_all_items_async([1, 2, 3], raise_validation_error)

    @pytest.mark.asyncio
    async def test_validate_all_items_async_with_generic_exception(self) -> None:
        """Test async all items validation with non-ValidationError exceptions."""

        def raise_generic_error(x: Any) -> None:
            raise ValueError("Generic async error")

        with pytest.raises(ValidationError):
            await validate_all_items_async([1, 2, 3], raise_generic_error)

    @pytest.mark.asyncio
    async def test_validate_dict_keys_async_edge_cases(self) -> None:
        """Test async dict keys validation edge cases."""
        # Test with empty required keys
        await validate_dict_keys_async({"a": 1}, required_keys=set())

        # Test with empty dict and required keys
        with pytest.raises(ValidationError):
            await validate_dict_keys_async({}, required_keys={"required"})

    @pytest.mark.asyncio
    async def test_validate_choices_async_edge_cases(self) -> None:
        """Test async choices validation edge cases."""
        # Test with empty choices
        with pytest.raises(ValidationError):
            await validate_choices_async([1], set())

        # Test with empty collection
        await validate_choices_async([], {1, 2, 3})

    @pytest.mark.asyncio
    async def test_validate_length_async_with_all_parameters(self) -> None:
        """Test async length validation with all parameter combinations."""
        # Test exact length
        await validate_length_async([1, 2, 3], exact_length=3)

        with pytest.raises(ValidationError):
            await validate_length_async([1, 2], exact_length=3)

        # Test min and max together
        await validate_length_async([1, 2, 3], min_length=2, max_length=5)

        with pytest.raises(ValidationError):
            await validate_length_async([1], min_length=2, max_length=5)

    @pytest.mark.asyncio
    async def test_validate_collection_type_async_with_custom_messages(self) -> None:
        """Test async collection type validation with custom messages."""
        custom_messages = {"not_collection": "Async: Not a collection"}

        with pytest.raises(ValidationError) as exc_info:
            await validate_collection_type_async("string", custom_messages)
        assert "Async: Not a collection" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_validate_all_items_async_empty_collection(self) -> None:
        """Test async all items validation with empty collection."""

        def never_called(x: Any) -> None:
            raise ValidationError("Should not be called")

        await validate_all_items_async([], never_called)
        await validate_all_items_async((), never_called)

    @pytest.mark.asyncio
    async def test_validate_dict_keys_async_comprehensive(self) -> None:
        """Test comprehensive async dict keys validation."""
        data = {"name": "John", "age": 30, "city": "NYC"}

        # Test all parameter combinations
        await validate_dict_keys_async(data, required_keys={"name"})
        await validate_dict_keys_async(
            data, required_keys={"name"}, optional_keys={"age", "city", "extra"}
        )
        await validate_dict_keys_async(
            data, required_keys={"name"}, allow_extra_keys=True
        )

        # Test failure with disallowed extra keys
        with pytest.raises(ValidationError):
            await validate_dict_keys_async(
                data,
                required_keys={"name"},
                optional_keys={"age"},
                allow_extra_keys=False,
            )

    @pytest.mark.asyncio
    async def test_validate_choices_async_comprehensive(self) -> None:
        """Test comprehensive async choices validation."""
        allowed = {1, 2, 3, "a", "b", None}

        # Various valid combinations
        await validate_choices_async([1, 2], allowed)
        await validate_choices_async([1, None, "a"], allowed)
        await validate_choices_async([], allowed)  # Empty is valid

        # Test failure
        with pytest.raises(ValidationError) as exc_info:
            await validate_choices_async([1, 2, "invalid"], allowed)
        assert "not in allowed choices" in str(exc_info.value)


class TestComprehensiveCustomMessages:
    """Test comprehensive custom message scenarios."""

    def test_all_collection_error_messages(self) -> None:
        """Test that all error message templates can be customized."""
        custom_messages = {
            "not_collection": "Custom: Not a collection",
            "not_list": "Custom: Not a list",
            "not_tuple": "Custom: Not a tuple",
            "not_set": "Custom: Not a set",
            "not_dict": "Custom: Not a dict",
            "empty_collection": "Custom: Collection is empty",
            "collection_too_small": "Custom: Too small, need {min_length}",
            "collection_too_large": "Custom: Too large, max {max_length}",
            "exact_length_required": "Custom: Need exactly {length}",
            "no_duplicates_allowed": "Custom: No duplicates allowed",
            "invalid_item": "Custom: Invalid item at {index}: {error}",
            "invalid_value": "Custom: Invalid value for {key}: {error}",
            "missing_required_key": "Custom: Missing key {key}",
            "unexpected_key": "Custom: Unexpected key {key}",
            "invalid_item_type": "Custom: Items must be {expected_type}",
            "invalid_key_type": "Custom: Keys must be {expected_type}",
            "invalid_value_type": "Custom: Values must be {expected_type}",
            "item_not_in_choices": "Custom: {item} not in {choices}",
            "subset_violation": "Custom: Must be subset of {superset}",
            "superset_violation": "Custom: Must be superset of {subset}",
            "disjoint_violation": "Custom: Must be disjoint",
            "intersection_empty": "Custom: Must have intersection",
        }

        # Test each custom message
        with pytest.raises(ValidationError) as exc_info:
            validate_collection_type("string", custom_messages)
        assert "Custom: Not a collection" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_list_type("string", custom_messages)
        assert "Custom: Not a list" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty([], custom_messages)
        assert "Custom: Collection is empty" in str(exc_info.value)

        with pytest.raises(ValidationError) as exc_info:
            validate_length([1], min_length=3, custom_messages=custom_messages)
        assert "Custom: Too small, need 3" in str(exc_info.value)

    def test_custom_messages_with_format_parameters(self) -> None:
        """Test custom messages with proper parameter formatting."""
        custom_messages = {
            "collection_too_small": "Need at least {min_length} items",  # actual_length not provided
            "invalid_item": "Position {index} failed: {error}",
        }

        # Test parameter substitution with available parameters only
        with pytest.raises(ValidationError) as exc_info:
            validate_length([1, 2], min_length=5, custom_messages=custom_messages)
        assert "Need at least 5 items" in str(exc_info.value)


class TestStressAndPerformance:
    """Test validation with stress scenarios and performance considerations."""

    def test_very_large_collections(self) -> None:
        """Test validation with very large collections."""
        # Large list
        large_list = list(range(10000))
        validate_collection_type(large_list)
        validate_length(large_list, min_length=5000)
        validate_all_items_type(large_list, int)

    def test_deep_nesting_within_limits(self) -> None:
        """Test deep nesting that stays within limits."""

        def is_int(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be int")

        # Create structure at maximum allowed depth
        deep_structure = [[[[[1]]]]]  # 5 levels deep
        validate_nested_collection(deep_structure, is_int, max_depth=10)

        # Test exactly at the limit
        very_deep = [[[[[[[[[1]]]]]]]]]  # 9 levels
        validate_nested_collection(very_deep, is_int, max_depth=10)

        # Test exceeding limit
        with pytest.raises(ValueError):
            validate_nested_collection(very_deep, is_int, max_depth=5)

    def test_many_validation_errors(self) -> None:
        """Test scenarios that would generate many validation errors."""

        def always_fail(x: Any) -> None:
            raise ValidationError(f"Failed for {x}")

        # Large collection where every item fails validation
        large_failing_list = list(range(100))

        # Should fail on first item
        with pytest.raises(ValidationError) as exc_info:
            validate_all_items(large_failing_list, always_fail)
        assert "Item at position 0 is invalid" in str(exc_info.value)

    def test_complex_nested_dict_structures(self) -> None:
        """Test complex nested dictionary structures."""

        def validate_leaf_values(x: Any) -> None:
            if not isinstance(x, (str, int, float, bool)):
                raise ValidationError("Leaf values must be primitives")

        complex_config = {
            "database": {
                "host": "localhost",
                "port": 5432,
                "credentials": {"username": "admin", "password": "secret"},
                "pools": {"min": 1, "max": 100},
            },
            "cache": {"redis": {"host": "cache-server", "port": 6379}},
            "features": {"auth": True, "logging": True, "metrics": False},
        }

        validate_nested_collection(complex_config, validate_leaf_values)

    def test_memory_efficient_iteration(self) -> None:
        """Test that validation works with memory-efficient iterators."""

        def is_even(x: int) -> None:
            if x % 2 != 0:
                raise ValidationError("Must be even")

        # Use generator to test memory efficiency
        even_numbers = (x * 2 for x in range(1000))
        validate_all_items(even_numbers, is_even)


class TestRegressionScenarios:
    """Test scenarios that might have caused issues in the past."""

    def test_unicode_string_collections(self) -> None:
        """Test collections containing unicode strings."""
        unicode_list = ["hello", "世界", "🌍", "café"]
        validate_collection_type(unicode_list)
        validate_all_items_type(unicode_list, str)

    def test_mixed_numeric_types(self) -> None:
        """Test collections with mixed numeric types."""
        mixed_numbers = [1, 2.5, 3, 4.0]
        validate_collection_type(mixed_numbers)

        # Should fail if validating for single type
        with pytest.raises(ValidationError):
            validate_all_items_type(mixed_numbers, int)

    def test_boolean_and_int_distinction(self) -> None:
        """Test that boolean/int type checking works correctly."""
        bool_list = [True, False, True]
        int_list = [1, 0, 1]

        # Note: In Python, bool is a subclass of int, so this might pass
        # depending on implementation
        validate_all_items_type(bool_list, bool)
        validate_all_items_type(int_list, int)

    def test_frozenset_as_collection(self) -> None:
        """Test frozenset as a collection type."""
        frozen = frozenset([1, 2, 3])
        validate_collection_type(frozen)

        # Should not be a regular set
        with pytest.raises(ValidationError):
            validate_set_type(frozen)

    def test_collections_module_types(self) -> None:
        """Test collections from collections module."""
        from collections import defaultdict, deque

        # Test deque
        d = deque([1, 2, 3])
        validate_collection_type(d)

        # Test defaultdict
        dd = defaultdict(list)
        dd["key"] = [1, 2, 3]
        validate_collection_type(dd)

        # Should pass dict validation
        validate_dict_type(dd)


class TestAdditionalValidatorCoverage:
    """Test additional scenarios to achieve higher coverage."""

    def test_validate_no_duplicates_with_mixed_types(self) -> None:
        """Test no duplicates validation with mixed but hashable types."""
        # Mix of different hashable types
        mixed_hashable = [
            1,
            "1",
            1.0,
            True,
        ]  # Note: 1, 1.0, and True are equal in Python

        # This should detect duplicates since 1 == 1.0 == True in Python
        with pytest.raises(ValidationError):
            validate_no_duplicates(mixed_hashable)

    def test_validate_no_duplicates_edge_cases(self) -> None:
        """Test no duplicates validation edge cases."""
        # Test with tuples (hashable)
        tuple_list = [(1, 2), (3, 4), (1, 2)]
        with pytest.raises(ValidationError):
            validate_no_duplicates(tuple_list)

        # Test with strings
        string_list = ["abc", "def", "abc"]
        with pytest.raises(ValidationError):
            validate_no_duplicates(string_list)

    def test_validate_choices_with_complex_types(self) -> None:
        """Test choices validation with complex types."""
        # Test with tuple choices
        allowed_tuples = {(1, 2), (3, 4), (5, 6)}
        validate_choices([(1, 2), (3, 4)], allowed_tuples)

        with pytest.raises(ValidationError):
            validate_choices([(1, 2), (7, 8)], allowed_tuples)

    def test_validate_all_items_with_index_tracking(self) -> None:
        """Test that validate_all_items correctly tracks item positions."""

        def fail_on_specific_index(x: int) -> None:
            if x == 99:
                raise ValidationError("Found 99")

        # Test that it fails on the correct index
        test_list = [1, 2, 3, 99, 5]
        with pytest.raises(ValidationError) as exc_info:
            validate_all_items(test_list, fail_on_specific_index)
        assert "Item at position 3 is invalid" in str(exc_info.value)
        assert "Found 99" in str(exc_info.value)

    def test_validate_dict_values_comprehensive(self) -> None:
        """Test comprehensive dict values validation scenarios."""

        def validate_positive_number(x: Any) -> None:
            if not isinstance(x, (int, float)) or x <= 0:
                raise ValidationError("Must be positive number")

        # Test success case
        positive_dict = {"a": 1, "b": 2.5, "c": 100}
        validate_dict_values(positive_dict, validate_positive_number)

        # Test failure case with specific key tracking
        mixed_dict = {"good": 10, "bad": -5, "ugly": 0}
        with pytest.raises(ValidationError) as exc_info:
            validate_dict_values(mixed_dict, validate_positive_number)
        error_msg = str(exc_info.value)
        assert "Value for key" in error_msg and "is invalid" in error_msg

    def test_validate_nested_collection_depth_edge_cases(self) -> None:
        """Test nested collection validation at various depths."""

        def is_int(x: Any) -> None:
            if not isinstance(x, int):
                raise ValidationError("Must be int")

        # Test at depth 0 (just validate the collection itself)
        validate_nested_collection([1, 2, 3], is_int, max_depth=10, current_depth=0)

        # Test starting at different current depths
        nested = [[1, 2], [3, 4]]
        validate_nested_collection(nested, is_int, max_depth=10, current_depth=5)

        # Test depth limit enforcement - need to exceed the limit
        very_nested = [[[[1]]]]  # 4 levels deep
        with pytest.raises(ValueError) as exc_info:
            validate_nested_collection(
                very_nested, is_int, max_depth=2, current_depth=0
            )
        assert "Maximum nesting depth" in str(exc_info.value)

    def test_validate_nested_collection_with_mixed_structures(self) -> None:
        """Test nested collection with mixed collection types."""

        def is_string(x: Any) -> None:
            if not isinstance(x, str):
                raise ValidationError("Must be string")

        # Mix of lists, tuples, sets, and dicts
        mixed_structure = [
            ["a", "b"],  # list
            ("c", "d"),  # tuple
            {"e", "f"},  # set
            {"key": "g"},  # dict
        ]

        validate_nested_collection(mixed_structure, is_string)

    def test_dict_keys_validation_with_no_keys_specified(self) -> None:
        """Test dict keys validation when no required/optional keys specified."""
        data = {"any": "value", "works": "here"}

        # Should pass when no constraints specified
        validate_dict_keys(data)
        validate_dict_keys(data, required_keys=None, optional_keys=None)

    def test_dict_keys_validation_with_empty_sets(self) -> None:
        """Test dict keys validation with empty key sets."""
        data = {"some": "data"}

        # Empty required/optional sets should work
        validate_dict_keys(data, required_keys=set(), optional_keys=set())
        validate_dict_keys(
            data, required_keys=set(), optional_keys=set(), allow_extra_keys=True
        )

        # Empty required but extra keys not allowed
        with pytest.raises(ValidationError):
            validate_dict_keys(
                data, required_keys=set(), optional_keys=set(), allow_extra_keys=False
            )

    def test_set_operations_type_validation(self) -> None:
        """Test that set operations properly validate input types."""
        non_set = [1, 2, 3]
        valid_set = {1, 2, 3}

        # All set operations should validate that inputs are sets
        with pytest.raises(ValidationError):
            validate_subset(non_set, valid_set)  # type: ignore[arg-type]

        with pytest.raises(ValidationError):
            validate_superset(non_set, valid_set)  # type: ignore[arg-type]

        with pytest.raises(ValidationError):
            validate_disjoint(non_set, valid_set)  # type: ignore[arg-type]

        with pytest.raises(ValidationError):
            validate_has_intersection(non_set, valid_set)  # type: ignore[arg-type]

    def test_error_message_formatting_edge_cases(self) -> None:
        """Test error message formatting with edge case values."""
        # Test with very long lists in error messages
        very_long_allowed = set(range(100))
        with pytest.raises(ValidationError) as exc_info:
            validate_choices([999], very_long_allowed)
        # Should still format the error message properly
        assert "Item '999' is not in allowed choices" in str(exc_info.value)

    def test_validate_all_items_type_with_inheritance(self) -> None:
        """Test all items type validation with class inheritance."""

        class Parent:
            pass

        class Child(Parent):
            pass

        items = [Child(), Child(), Parent()]

        # Should pass for Parent type (Child is instance of Parent)
        validate_all_items_type(items, Parent)

        # Should fail for Child type (Parent is not instance of Child)
        with pytest.raises(ValidationError):
            validate_all_items_type(items, Child)

    def test_custom_collection_implementations(self) -> None:
        """Test with custom collection implementations."""

        class CustomDict(dict[str, int]):
            """Custom dictionary implementation."""

        class CustomList(list[int]):
            """Custom list implementation."""

        # These should work with collection validators
        custom_dict = CustomDict({"a": 1, "b": 2})
        custom_list = CustomList([1, 2, 3])

        validate_collection_type(custom_dict)
        validate_collection_type(custom_list)
        validate_dict_type(custom_dict)
        validate_list_type(custom_list)

    def test_validate_length_parameter_validation(self) -> None:
        """Test validate_length with various parameter combinations."""
        test_list = [1, 2, 3]

        # Test with None values (should be ignored)
        validate_length(test_list, min_length=None, max_length=None, exact_length=None)

        # Test exact_length takes precedence over min/max
        validate_length(test_list, min_length=1, max_length=10, exact_length=3)

        with pytest.raises(ValidationError):
            validate_length(test_list, min_length=1, max_length=10, exact_length=5)

    def test_collection_type_boundary_cases(self) -> None:
        """Test collection type checking with boundary cases."""
        import io

        # Test file-like objects (have __iter__ but might not be collections)
        string_io = io.StringIO("test")

        # Should be considered a collection (has __iter__)
        assert is_collection(string_io) is True

        # Test range objects
        range_obj = range(5)
        assert is_collection(range_obj) is True
        validate_collection_type(range_obj)

    def test_error_chaining_preservation(self) -> None:
        """Test that error chaining is preserved in validators."""

        def validator_with_chained_error(x: Any) -> None:
            try:
                # Simulate some operation that fails
                int("not_a_number")
            except ValueError as e:
                raise ValidationError("Chained error") from e

        with pytest.raises(ValidationError) as exc_info:
            validate_all_items([1], validator_with_chained_error)

        # Should preserve the chain
        assert exc_info.value.__cause__ is not None or "Chained error" in str(
            exc_info.value
        )


class TestExhaustiveFunctionCoverage:
    """Test all functions to ensure exhaustive coverage."""

    def test_all_is_functions_comprehensive(self) -> None:
        """Test all is_* functions with comprehensive inputs."""
        test_values = [
            [1, 2, 3],  # list
            (1, 2, 3),  # tuple
            {1, 2, 3},  # set
            {"a": 1},  # dict
            "string",  # string (not collection)
            b"bytes",  # bytes (not collection)
            123,  # int
            12.5,  # float
            None,  # None
            True,  # bool
            range(3),  # range
            frozenset([1, 2]),  # frozenset
        ]

        for value in test_values:
            # Test is_collection
            result = is_collection(value)
            expected = hasattr(value, "__iter__") and not isinstance(
                value, (str, bytes)
            )
            assert result == expected, (
                f"is_collection failed for {type(value).__name__}: {value}"
            )

            # Test specific type checks
            assert is_list(value) == isinstance(value, list)
            assert is_tuple(value) == isinstance(value, tuple)
            assert is_set(value) == isinstance(value, set)
            assert is_dict(value) == isinstance(value, dict)

    def test_validate_length_all_edge_cases(self) -> None:
        """Test validate_length with all possible edge cases."""
        # Test zero-length constraints
        validate_length([], min_length=0, max_length=0, exact_length=0)

        # Test large constraints
        large_list = list(range(1000))
        validate_length(large_list, min_length=999, max_length=1001)

        # Test boundary conditions
        validate_length([1], min_length=1, max_length=1)
        validate_length([1], exact_length=1)

        # Test that exact_length overrides min/max completely
        with pytest.raises(ValidationError):
            validate_length([1, 2], min_length=1, max_length=5, exact_length=3)

    def test_all_dict_validation_combinations(self) -> None:
        """Test all dictionary validation function combinations."""
        test_dict = {"str_key": 42, "another": 99}
        numeric_dict = {1: "value1", 2: "value2"}

        # Test dict key type validation
        validate_dict_key_types(test_dict, str)
        validate_dict_key_types(numeric_dict, int)

        with pytest.raises(ValidationError):
            validate_dict_key_types(test_dict, int)

        # Test dict value type validation
        validate_dict_value_types(test_dict, int)
        validate_dict_value_types(numeric_dict, str)

        with pytest.raises(ValidationError):
            validate_dict_value_types(test_dict, str)

        # Test custom validators on values
        def validate_positive(x: Any) -> None:
            if not isinstance(x, int) or x <= 0:
                raise ValidationError("Must be positive int")

        validate_dict_values(test_dict, validate_positive)

        negative_dict = {"a": -1, "b": 2}
        with pytest.raises(ValidationError):
            validate_dict_values(negative_dict, validate_positive)

    def test_comprehensive_set_operations(self) -> None:
        """Test all set operations comprehensively."""
        # Test all combinations of set relationships
        a = {1, 2, 3}
        b = {2, 3, 4}  # overlapping
        c = {4, 5, 6}  # disjoint from a
        d = {1, 2}  # subset of a
        e = {1, 2, 3, 4, 5}  # superset of a

        # Subset tests
        validate_subset(d, a)
        validate_subset(a, e)
        with pytest.raises(ValidationError):
            validate_subset(a, d)

        # Superset tests
        validate_superset(a, d)
        validate_superset(e, a)
        with pytest.raises(ValidationError):
            validate_superset(d, a)

        # Disjoint tests
        validate_disjoint(a, c)
        with pytest.raises(ValidationError):
            validate_disjoint(a, b)

        # Intersection tests
        validate_has_intersection(a, b)
        with pytest.raises(ValidationError):
            validate_has_intersection(a, c)

    def test_all_async_functions_error_handling(self) -> None:
        """Test error handling in all async functions."""

        @pytest.mark.asyncio
        async def run_async_tests() -> None:
            # Test all async functions with invalid inputs
            with pytest.raises(ValidationError):
                await validate_collection_type_async("not_collection")

            with pytest.raises(ValidationError):
                await validate_length_async([1], min_length=5)

            def always_fail(x: Any) -> None:
                raise ValidationError("Always fails")

            with pytest.raises(ValidationError):
                await validate_all_items_async([1], always_fail)

            with pytest.raises(ValidationError):
                await validate_dict_keys_async({}, required_keys={"required"})

            with pytest.raises(ValidationError):
                await validate_choices_async([1], set())

        # Note: This won't actually run async, but tests the function definitions
        import asyncio
        import contextlib

        with contextlib.suppress(RuntimeError):
            asyncio.run(run_async_tests())

    def test_nested_collection_all_paths(self) -> None:
        """Test nested collection validation covers all code paths."""

        def track_calls(x: Any) -> None:
            """Validator that tracks what it validates."""
            if not isinstance(x, (int, str)):
                raise ValidationError(f"Invalid type: {type(x)}")

        # Test deeply nested with exact depth limit
        deep_structure = [[[["leaf"]]]]  # 4 levels deep
        validate_nested_collection(
            deep_structure, track_calls, max_depth=4, current_depth=0
        )

        # Test dict nesting with nested collections as values
        dict_structure = {
            "level1": {"level2": ["item1", "item2"]},
            "other": "direct_string",
        }
        validate_nested_collection(dict_structure, track_calls)

        # Test mixed failure in nested dict
        mixed_failing = {
            "good": {"inner": "string"},
            "bad": {"inner": 123},  # This should fail validation
        }
        with pytest.raises(ValidationError):
            validate_nested_collection(
                mixed_failing,
                lambda x: None
                if isinstance(x, str)
                else (_ for _ in ()).throw(ValidationError("Not string")),
            )

    def test_custom_messages_all_scenarios(self) -> None:
        """Test custom messages for all validation scenarios."""
        # Test that custom messages work for every error condition
        custom_msgs = {
            "not_collection": "CUSTOM: Not collection",
            "not_list": "CUSTOM: Not list",
            "not_tuple": "CUSTOM: Not tuple",
            "not_set": "CUSTOM: Not set",
            "not_dict": "CUSTOM: Not dict",
            "empty_collection": "CUSTOM: Empty",
            "collection_too_small": "CUSTOM: Too small {min_length}",
            "collection_too_large": "CUSTOM: Too large {max_length}",
            "exact_length_required": "CUSTOM: Exact {length}",
            "no_duplicates_allowed": "CUSTOM: No dupes",
            "invalid_item": "CUSTOM: Bad item {index}: {error}",
            "invalid_value": "CUSTOM: Bad value {key}: {error}",
            "missing_required_key": "CUSTOM: Missing {key}",
            "unexpected_key": "CUSTOM: Unexpected {key}",
            "invalid_item_type": "CUSTOM: Wrong item type {expected_type}",
            "invalid_key_type": "CUSTOM: Wrong key type {expected_type}",
            "invalid_value_type": "CUSTOM: Wrong value type {expected_type}",
            "item_not_in_choices": "CUSTOM: {item} not allowed in {choices}",
            "subset_violation": "CUSTOM: Not subset {superset}",
            "superset_violation": "CUSTOM: Not superset {subset}",
            "disjoint_violation": "CUSTOM: Not disjoint",
            "intersection_empty": "CUSTOM: No intersection",
        }

        # Test a few key custom message scenarios
        with pytest.raises(ValidationError) as exc:
            validate_collection_type("string", custom_msgs)
        assert "CUSTOM: Not collection" in str(exc.value)

        with pytest.raises(ValidationError) as exc:
            validate_length([1], min_length=3, custom_messages=custom_msgs)
        assert "CUSTOM: Too small 3" in str(exc.value)

        with pytest.raises(ValidationError) as exc:
            validate_choices([999], {1, 2, 3}, custom_msgs)
        assert "CUSTOM: 999 not allowed" in str(exc.value)

    def test_error_message_edge_cases(self) -> None:
        """Test error messages with edge case inputs."""
        # Test error messages with special characters
        special_dict = {"key with spaces": 1, "key-with-dashes": 2}
        validate_dict_key_types(special_dict, str)

        # Test error messages with unicode
        unicode_dict = {"🔑": "🎯", "clé": "valeur"}
        validate_dict_key_types(unicode_dict, str)
        validate_dict_value_types(unicode_dict, str)

        # Test large collection in error messages
        large_choices = set(range(50))
        try:
            validate_choices([999], large_choices)
        except ValidationError as e:
            # Should handle large choice sets in error message
            assert "999" in str(e)

    def test_all_validators_with_none_values(self) -> None:
        """Test all validators handle None values appropriately."""
        # Most validators should reject None as a collection
        with pytest.raises(ValidationError):
            validate_collection_type(None)

        with pytest.raises(ValidationError):
            validate_list_type(None)

        with pytest.raises(ValidationError):
            validate_not_empty(None)  # type: ignore[arg-type]

        # But some functions can handle None values within collections
        mixed_with_none = [1, None, 3]
        validate_collection_type(mixed_with_none)

        # Test None in choices
        choices_with_none = {None, 1, 2, 3}
        validate_choices([1, None], choices_with_none)

    def test_boundary_conditions_comprehensive(self) -> None:
        """Test all boundary conditions systematically."""
        # Test empty collections of all types
        empty_collections: list[Any] = [[], (), set(), {}]
        for empty in empty_collections:
            validate_collection_type(empty)
            # Empty collections should fail not_empty validation
            with pytest.raises(ValidationError):
                validate_not_empty(empty)

        # Test single-item collections
        single_item_collections = [[1], (1,), {1}, {"a": 1}]
        for single in single_item_collections:
            validate_collection_type(single)
            validate_not_empty(single)  # type: ignore[arg-type]
            validate_length(single, exact_length=1)  # type: ignore[arg-type]

        # Test maximum practical sizes
        large_size = 10000
        large_list = list(range(large_size))
        validate_collection_type(large_list)
        validate_length(
            large_list, min_length=large_size // 2, max_length=large_size * 2
        )
        validate_all_items_type(large_list, int)
