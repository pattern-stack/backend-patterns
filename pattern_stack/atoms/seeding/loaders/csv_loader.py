"""CSV seed file loader.

Loads seed definitions from CSV files for single entity types.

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

For multiple entity types, use YAML or JSON format instead.
"""

import csv
from pathlib import Path

from pattern_stack.atoms.seeding.loaders.yaml_loader import (
    _SPEC_REGISTRY,
)
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec, spec_from_dict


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
        ValueError: If entity type not registered or invalid format
    """
    # Infer entity type from filename
    entity_type = path.stem.lower()

    if entity_type not in _SPEC_REGISTRY:
        raise ValueError(
            f"Unknown entity type: '{entity_type}' (from filename '{path.name}'). "
            f"Registered types: {list(_SPEC_REGISTRY.keys())}. "
            "Register specs with register_spec() before loading."
        )

    spec_class = _SPEC_REGISTRY[entity_type]
    plan = SeedPlan(source_file=str(path))

    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        if "seed_key" not in (reader.fieldnames or []):
            raise ValueError(
                f"CSV file must have a 'seed_key' column. "
                f"Found columns: {reader.fieldnames}"
            )

        for row in reader:
            # Skip empty rows
            if not row.get("seed_key"):
                continue

            # Convert empty strings to None
            cleaned = {
                k: (v if v.strip() else None)
                for k, v in row.items()
                if k  # Skip empty column names
            }

            spec = spec_from_dict(spec_class, cleaned)
            plan.add(spec)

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
    # Temporarily register spec
    old_registry = dict(_SPEC_REGISTRY)
    _SPEC_REGISTRY[entity_type] = spec_class

    try:
        # Load using the overridden registry
        plan = SeedPlan(source_file=str(path))

        with open(path, encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)

            if "seed_key" not in (reader.fieldnames or []):
                raise ValueError(
                    f"CSV file must have a 'seed_key' column. "
                    f"Found columns: {reader.fieldnames}"
                )

            for row in reader:
                if not row.get("seed_key"):
                    continue

                cleaned = {k: (v if v.strip() else None) for k, v in row.items() if k}

                spec = spec_from_dict(spec_class, cleaned)
                plan.add(spec)

        return plan

    finally:
        # Restore original registry
        _SPEC_REGISTRY.clear()
        _SPEC_REGISTRY.update(old_registry)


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
    import io

    plan = SeedPlan()

    reader = csv.DictReader(io.StringIO(content))

    if "seed_key" not in (reader.fieldnames or []):
        raise ValueError(
            f"CSV must have a 'seed_key' column. Found: {reader.fieldnames}"
        )

    for row in reader:
        if not row.get("seed_key"):
            continue

        cleaned = {k: (v if v.strip() else None) for k, v in row.items() if k}

        spec = spec_from_dict(spec_class, cleaned)
        plan.add(spec)

    return plan
