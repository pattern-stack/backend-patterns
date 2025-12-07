"""Error handling utilities for seed loaders.

Provides consistent, user-friendly error messages across all loader formats.
"""

import csv
import json
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any

import yaml

if TYPE_CHECKING:
    from csv import DictReader


class SeedFileError(ValueError):
    """Error loading or parsing a seed file."""


def parse_yaml(content: str, source: str | Path | None = None) -> dict[str, Any]:
    """Parse YAML content with user-friendly error messages.

    Args:
        content: YAML string to parse
        source: Optional filename/path for error messages

    Returns:
        Parsed data as dict

    Raises:
        SeedFileError: On syntax errors or invalid format
    """
    source_name = Path(source).name if source else "YAML content"

    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError as e:
        if hasattr(e, "problem_mark") and e.problem_mark:
            mark = e.problem_mark
            problem = getattr(e, "problem", str(e))
            raise SeedFileError(
                f"YAML syntax error in '{source_name}' at line {mark.line + 1}, "
                f"column {mark.column + 1}: {problem}"
            ) from e
        raise SeedFileError(f"YAML syntax error in '{source_name}': {e}") from e

    if not isinstance(data, dict):
        raise SeedFileError(
            f"Invalid format in '{source_name}': expected a mapping at root level, "
            f"got {type(data).__name__}. Seed files should have entity types as top-level keys."
        )

    return data


def parse_json(content: str, source: str | Path | None = None) -> dict[str, Any]:
    """Parse JSON content with user-friendly error messages.

    Args:
        content: JSON string to parse
        source: Optional filename/path for error messages

    Returns:
        Parsed data as dict

    Raises:
        SeedFileError: On syntax errors or invalid format
    """
    source_name = Path(source).name if source else "JSON content"

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        raise SeedFileError(
            f"JSON syntax error in '{source_name}' at line {e.lineno}, "
            f"column {e.colno}: {e.msg}"
        ) from e

    if not isinstance(data, dict):
        raise SeedFileError(
            f"Invalid format in '{source_name}': expected an object at root level, "
            f"got {type(data).__name__}. Seed files should have entity types as top-level keys."
        )

    return data


def parse_csv_reader(
    file_handle: IO[str], source: str | Path | None = None
) -> "tuple[DictReader[str], list[str]]":
    """Create a CSV DictReader with error handling.

    Args:
        file_handle: Open file handle
        source: Optional filename/path for error messages

    Returns:
        Tuple of (DictReader, fieldnames list)

    Raises:
        SeedFileError: On CSV parsing errors
    """
    source_name = Path(source).name if source else "CSV content"

    try:
        reader = csv.DictReader(file_handle)
        fieldnames = list(reader.fieldnames or [])
    except csv.Error as e:
        raise SeedFileError(
            f"CSV parsing error in '{source_name}': {e}. "
            "Check that the file is valid CSV format."
        ) from e

    if "seed_key" not in fieldnames:
        raise SeedFileError(
            f"CSV file '{source_name}' must have a 'seed_key' column. "
            f"Found columns: {fieldnames}"
        )

    return reader, fieldnames


def row_error(
    source: str | Path | None, row_num: int, seed_key: str | None, error: Exception
) -> SeedFileError:
    """Create a user-friendly error for a specific row.

    Args:
        source: Filename/path
        row_num: 1-indexed row number
        seed_key: The seed_key value if available
        error: Original exception

    Returns:
        SeedFileError with context
    """
    source_name = Path(source).name if source else "seed file"
    key_info = f" (seed_key='{seed_key}')" if seed_key else ""
    return SeedFileError(
        f"Error in '{source_name}' at row {row_num}{key_info}: {error}"
    )
