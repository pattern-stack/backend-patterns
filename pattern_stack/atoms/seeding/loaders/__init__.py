"""Seed file loaders for YAML, JSON, and CSV formats.

Each loader parses a seed file and returns a SeedPlan containing
SeedSpec instances ready for execution.

Usage:
    from pattern_stack.atoms.seeding.loaders import load_seed_file

    plan = load_seed_file("seeds/demo.yaml")
    await plan.execute(ctx)

Supported formats:
- YAML (.yaml, .yml): Hierarchical seed definitions
- JSON (.json): Same structure as YAML
- CSV (.csv): Flat table format for single entity types (one entity type per file)
"""

from pathlib import Path
from typing import TYPE_CHECKING

from pattern_stack.atoms.seeding.loaders._errors import SeedFileError

if TYPE_CHECKING:
    from pattern_stack.atoms.seeding.spec import SeedPlan


def load_seed_file(path: str | Path) -> "SeedPlan":
    """Load a seed file and return a SeedPlan.

    Automatically detects format based on file extension.

    Args:
        path: Path to the seed file

    Returns:
        SeedPlan ready for execution

    Raises:
        ValueError: If file format is not supported
        FileNotFoundError: If file doesn't exist
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Seed file not found: {path}")

    suffix = path.suffix.lower()

    if suffix in (".yaml", ".yml"):
        from pattern_stack.atoms.seeding.loaders.yaml_loader import load_yaml

        return load_yaml(path)

    if suffix == ".json":
        from pattern_stack.atoms.seeding.loaders.json_loader import load_json

        return load_json(path)

    if suffix == ".csv":
        from pattern_stack.atoms.seeding.loaders.csv_loader import load_csv

        return load_csv(path)

    raise ValueError(
        f"Unsupported seed file format: {suffix}. "
        "Supported formats: .yaml, .yml, .json, .csv"
    )


__all__ = ["SeedFileError", "load_seed_file"]
