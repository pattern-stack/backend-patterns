"""CSV seed file loader.

Loads seed definitions from CSV files for single entity types.

Limitations:
    CSV format only supports ONE entity type per file. The entity type is
    inferred from the filename (e.g., transactions.csv → "transactions").
    For multiple entity types in a single file, use YAML or JSON format instead.

CSV format:
- First row: column headers (field names)
- Must include 'seed_key' column
- Entity type inferred from filename (e.g., transactions.csv → transactions)

Example (transactions.csv):
```csv
seed_key,account,amount,description,category,budget_owner_type
groceries-jan-5,joint-checking,-125.50,Costco Weekly Shopping,groceries,shared
gas-jan-7,joint-checking,-45.00,Shell Gas Station,transportation,personal
```
"""

import io
from pathlib import Path
from typing import TYPE_CHECKING

from pattern_stack.atoms.seeding.loaders._errors import (
    SeedFileError,
    parse_csv_reader,
    row_error,
)
from pattern_stack.atoms.seeding.loaders.yaml_loader import (
    _SPEC_REGISTRY,
)
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec, spec_from_dict

if TYPE_CHECKING:
    from csv import DictReader


def _process_csv_rows(
    reader: "DictReader[str]",
    spec_class: type[SeedSpec],
    plan: SeedPlan,
    source: str | Path | None = None,
) -> None:
    """Process CSV rows into specs.

    Args:
        reader: CSV DictReader
        spec_class: SeedSpec class to instantiate
        plan: SeedPlan to add specs to
        source: Optional source file for error messages
    """
    for row_num, row in enumerate(reader, start=2):  # start=2 for 1-indexed + header
        # Skip empty rows
        if not row.get("seed_key"):
            continue

        # Convert empty strings to None
        cleaned = {
            k: (v if v.strip() else None)
            for k, v in row.items()
            if k  # Skip empty cols
        }

        try:
            spec = spec_from_dict(spec_class, cleaned)
            plan.add(spec)
        except (ValueError, TypeError) as e:
            raise row_error(source, row_num, row.get("seed_key"), e) from e


def load_csv(path: Path) -> SeedPlan:
    """Load a CSV seed file into a SeedPlan.

    The entity type is inferred from the filename:
    - transactions.csv → "transactions"
    - households.csv → "households"

    Args:
        path: Path to the CSV file

    Returns:
        SeedPlan with loaded specs

    Raises:
        SeedFileError: If entity type not registered or invalid format
    """
    # Infer entity type from filename
    entity_type = path.stem.lower()

    if entity_type not in _SPEC_REGISTRY:
        raise SeedFileError(
            f"Unknown entity type: '{entity_type}' (from filename '{path.name}'). "
            f"Registered types: {list(_SPEC_REGISTRY.keys())}. "
            "Register specs with register_spec() before loading."
        )

    spec_class = _SPEC_REGISTRY[entity_type]
    plan = SeedPlan(source_file=str(path))

    with open(path, encoding="utf-8", newline="") as f:
        reader, _ = parse_csv_reader(f, source=path)
        _process_csv_rows(reader, spec_class, plan, source=path)

    return plan


def load_csv_with_spec(
    path: Path,
    entity_type: str,
    spec_class: type[SeedSpec],
) -> SeedPlan:
    """Load a CSV file with explicit entity type and spec.

    Use when filename doesn't match entity type or for testing.

    Args:
        path: Path to the CSV file
        entity_type: Entity type name
        spec_class: SeedSpec class to use

    Returns:
        SeedPlan with loaded specs
    """
    plan = SeedPlan(source_file=str(path))

    with open(path, encoding="utf-8", newline="") as f:
        reader, _ = parse_csv_reader(f, source=path)
        _process_csv_rows(reader, spec_class, plan, source=path)

    return plan


def parse_csv_string(
    content: str,
    entity_type: str,
    spec_class: type[SeedSpec],
) -> SeedPlan:
    """Parse CSV content from a string.

    Args:
        content: CSV content as string
        entity_type: Entity type name
        spec_class: SeedSpec class to use

    Returns:
        SeedPlan with parsed specs
    """
    plan = SeedPlan()
    reader, _ = parse_csv_reader(io.StringIO(content))
    _process_csv_rows(reader, spec_class, plan)
    return plan
