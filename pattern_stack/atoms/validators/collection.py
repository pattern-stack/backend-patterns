"""Collection validation utilities.

This module provides comprehensive validation functions for collections like lists,
tuples, sets, dictionaries, and other iterable types. All validators are pure
functions with clear error messages and internationalization support.
"""

from collections.abc import Callable, Iterable
from typing import Any

from pattern_stack.atoms.validators.string import ValidationError, _format_error

# Collection error message templates
COLLECTION_ERROR_MESSAGES = {
    "not_collection": "Value must be a collection (list, tuple, set, etc.)",
    "not_list": "Value must be a list",
    "not_tuple": "Value must be a tuple",
    "not_set": "Value must be a set",
    "not_dict": "Value must be a dictionary",
    "not_iterable": "Value must be iterable",
    "empty_collection": "Collection cannot be empty",
    "collection_too_small": "Collection must have at least {min_length} items",
    "collection_too_large": "Collection must have at most {max_length} items",
    "exact_length_required": "Collection must have exactly {length} items",
    "duplicate_items": "Collection contains duplicate items",
    "no_duplicates_allowed": "Collection must not contain duplicates",
    "invalid_item": "Item at position {index} is invalid: {error}",
    "invalid_key": "Key '{key}' is invalid: {error}",
    "invalid_value": "Value for key '{key}' is invalid: {error}",
    "missing_required_key": "Required key '{key}' is missing",
    "unexpected_key": "Unexpected key '{key}' found",
    "invalid_item_type": "All items must be of type {expected_type}",
    "invalid_key_type": "All keys must be of type {expected_type}",
    "invalid_value_type": "All values must be of type {expected_type}",
    "item_not_in_choices": "Item '{item}' is not in allowed choices: {choices}",
    "subset_violation": "Collection must be a subset of {superset}",
    "superset_violation": "Collection must be a superset of {subset}",
    "disjoint_violation": "Collections must be disjoint (have no common elements)",
    "intersection_empty": "Collections must have at least one common element",
}

CollectionType = list[Any] | tuple[Any, ...] | set[Any] | dict[Any, Any]


def is_collection(value: Any) -> bool:
    """Check if value is a collection (excluding strings)."""
    return hasattr(value, "__iter__") and not isinstance(value, (str, bytes))


def is_list(value: Any) -> bool:
    """Check if value is a list."""
    return isinstance(value, list)


def is_tuple(value: Any) -> bool:
    """Check if value is a tuple."""
    return isinstance(value, tuple)


def is_set(value: Any) -> bool:
    """Check if value is a set."""
    return isinstance(value, set)


def is_dict(value: Any) -> bool:
    """Check if value is a dictionary."""
    return isinstance(value, dict)


def validate_collection_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a collection."""
    if not is_collection(value):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_collection", custom_messages=messages))


def validate_list_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a list."""
    if not is_list(value):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_list", custom_messages=messages))


def validate_tuple_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a tuple."""
    if not is_tuple(value):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_tuple", custom_messages=messages))


def validate_set_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a set."""
    if not is_set(value):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_set", custom_messages=messages))


def validate_dict_type(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that value is a dictionary."""
    if not is_dict(value):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(_format_error("not_dict", custom_messages=messages))


def validate_not_empty(
    value: CollectionType, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that collection is not empty."""
    validate_collection_type(value, custom_messages)

    if len(value) == 0:
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("empty_collection", custom_messages=messages)
        )


def validate_length(
    value: CollectionType,
    min_length: int | None = None,
    max_length: int | None = None,
    exact_length: int | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate collection length constraints."""
    validate_collection_type(value, custom_messages)

    length = len(value)
    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    if exact_length is not None:
        if length != exact_length:
            raise ValidationError(
                _format_error(
                    "exact_length_required",
                    {"length": exact_length},
                    custom_messages=messages,
                )
            )
    else:
        if min_length is not None and length < min_length:
            raise ValidationError(
                _format_error(
                    "collection_too_small",
                    {"min_length": min_length},
                    custom_messages=messages,
                )
            )

        if max_length is not None and length > max_length:
            raise ValidationError(
                _format_error(
                    "collection_too_large",
                    {"max_length": max_length},
                    custom_messages=messages,
                )
            )


def validate_no_duplicates(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that list/tuple contains no duplicate items."""
    # Check if it's specifically list or tuple
    if not isinstance(value, (list, tuple)):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "invalid_collection_type",
                {"expected": "list or tuple"},
                custom_messages=messages,
            )
        )

    if len(value) != len(set(value)):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("no_duplicates_allowed", custom_messages=messages)
        )


def validate_all_items(
    value: Iterable[Any],
    validator: Callable[[Any], None],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate all items in collection using provided validator."""
    validate_collection_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for index, item in enumerate(value):
        try:
            validator(item)
        except ValidationError as e:
            raise ValidationError(
                _format_error(
                    "invalid_item",
                    {"index": index, "error": str(e)},
                    custom_messages=messages,
                )
            ) from e
        except Exception as e:
            raise ValidationError(
                _format_error(
                    "invalid_item",
                    {"index": index, "error": str(e)},
                    custom_messages=messages,
                )
            ) from e


def validate_all_items_type(
    value: Iterable[Any],
    expected_type: type,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that all items are of specified type."""
    validate_collection_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for item in value:
        if not isinstance(item, expected_type):
            raise ValidationError(
                _format_error(
                    "invalid_item_type",
                    {"expected_type": expected_type.__name__},
                    custom_messages=messages,
                )
            )


def validate_choices(
    value: Iterable[Any],
    allowed_choices: set[Any],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that all items are in allowed choices."""
    validate_collection_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for item in value:
        if item not in allowed_choices:
            raise ValidationError(
                _format_error(
                    "item_not_in_choices",
                    {"item": item, "choices": list(allowed_choices)},
                    custom_messages=messages,
                )
            )


def validate_subset(
    value: set[Any], superset: set[Any], custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that collection is a subset of another collection."""
    validate_set_type(value, custom_messages)

    if not value.issubset(superset):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "subset_violation",
                {"superset": list(superset)},
                custom_messages=messages,
            )
        )


def validate_superset(
    value: set[Any], subset: set[Any], custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that collection is a superset of another collection."""
    validate_set_type(value, custom_messages)

    if not value.issuperset(subset):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error(
                "superset_violation", {"subset": list(subset)}, custom_messages=messages
            )
        )


def validate_disjoint(
    value: set[Any], other: set[Any], custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that two sets are disjoint (have no common elements)."""
    validate_set_type(value, custom_messages)

    if not value.isdisjoint(other):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("disjoint_violation", custom_messages=messages)
        )


def validate_has_intersection(
    value: set[Any], other: set[Any], custom_messages: dict[str, str] | None = None
) -> None:
    """Validate that two sets have at least one common element."""
    validate_set_type(value, custom_messages)

    if value.isdisjoint(other):
        messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
        raise ValidationError(
            _format_error("intersection_empty", custom_messages=messages)
        )


def validate_dict_keys(
    value: dict[Any, Any],
    required_keys: set[str] | None = None,
    optional_keys: set[str] | None = None,
    allow_extra_keys: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate dictionary keys."""
    validate_dict_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}
    value_keys = set(value.keys())

    # Check required keys
    if required_keys:
        missing_keys = required_keys - value_keys
        if missing_keys:
            for key in missing_keys:
                raise ValidationError(
                    _format_error(
                        "missing_required_key", {"key": key}, custom_messages=messages
                    )
                )

    # Check for unexpected keys
    if not allow_extra_keys:
        allowed_keys = set()
        if required_keys:
            allowed_keys.update(required_keys)
        if optional_keys:
            allowed_keys.update(optional_keys)

        unexpected_keys = value_keys - allowed_keys
        if unexpected_keys:
            for key in unexpected_keys:
                raise ValidationError(
                    _format_error(
                        "unexpected_key", {"key": key}, custom_messages=messages
                    )
                )


def validate_dict_values(
    value: dict[Any, Any],
    validator: Callable[[Any], None],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate all dictionary values using provided validator."""
    validate_dict_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for key, val in value.items():
        try:
            validator(val)
        except ValidationError as e:
            raise ValidationError(
                _format_error(
                    "invalid_value",
                    {"key": key, "error": str(e)},
                    custom_messages=messages,
                )
            ) from e
        except Exception as e:
            raise ValidationError(
                _format_error(
                    "invalid_value",
                    {"key": key, "error": str(e)},
                    custom_messages=messages,
                )
            ) from e


def validate_dict_key_types(
    value: dict[Any, Any],
    expected_type: type,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that all dictionary keys are of specified type."""
    validate_dict_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for key in value:
        if not isinstance(key, expected_type):
            raise ValidationError(
                _format_error(
                    "invalid_key_type",
                    {"expected_type": expected_type.__name__},
                    custom_messages=messages,
                )
            )


def validate_dict_value_types(
    value: dict[Any, Any],
    expected_type: type,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate that all dictionary values are of specified type."""
    validate_dict_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    for val in value.values():
        if not isinstance(val, expected_type):
            raise ValidationError(
                _format_error(
                    "invalid_value_type",
                    {"expected_type": expected_type.__name__},
                    custom_messages=messages,
                )
            )


def validate_nested_collection(
    value: CollectionType,
    item_validator: Callable[[Any], None],
    max_depth: int = 10,
    current_depth: int = 0,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Validate nested collections recursively."""
    if current_depth > max_depth:
        raise ValueError(f"Maximum nesting depth ({max_depth}) exceeded")

    validate_collection_type(value, custom_messages)

    messages = {**COLLECTION_ERROR_MESSAGES, **(custom_messages or {})}

    if isinstance(value, dict):
        for key, val in value.items():
            if is_collection(val):
                validate_nested_collection(
                    val, item_validator, max_depth, current_depth + 1, custom_messages
                )
            else:
                try:
                    item_validator(val)
                except ValidationError as e:
                    raise ValidationError(
                        _format_error(
                            "invalid_value",
                            {"key": key, "error": str(e)},
                            custom_messages=messages,
                        )
                    ) from e
    else:
        for index, item in enumerate(value):
            if is_collection(item):
                validate_nested_collection(
                    item, item_validator, max_depth, current_depth + 1, custom_messages
                )
            else:
                try:
                    item_validator(item)
                except ValidationError as e:
                    raise ValidationError(
                        _format_error(
                            "invalid_item",
                            {"index": index, "error": str(e)},
                            custom_messages=messages,
                        )
                    ) from e


# Async versions for consistency
async def validate_collection_type_async(
    value: Any, custom_messages: dict[str, str] | None = None
) -> None:
    """Async version of validate_collection_type."""
    validate_collection_type(value, custom_messages)


async def validate_length_async(
    value: CollectionType,
    min_length: int | None = None,
    max_length: int | None = None,
    exact_length: int | None = None,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_length."""
    validate_length(value, min_length, max_length, exact_length, custom_messages)


async def validate_all_items_async(
    value: Iterable[Any],
    validator: Callable[[Any], None],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_all_items."""
    validate_all_items(value, validator, custom_messages)


async def validate_dict_keys_async(
    value: dict[Any, Any],
    required_keys: set[str] | None = None,
    optional_keys: set[str] | None = None,
    allow_extra_keys: bool = True,
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_dict_keys."""
    validate_dict_keys(
        value, required_keys, optional_keys, allow_extra_keys, custom_messages
    )


async def validate_choices_async(
    value: Iterable[Any],
    allowed_choices: set[Any],
    custom_messages: dict[str, str] | None = None,
) -> None:
    """Async version of validate_choices."""
    validate_choices(value, allowed_choices, custom_messages)
