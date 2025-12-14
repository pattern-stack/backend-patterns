"""YAML seed file loader.

Loads seed definitions from YAML files with this structure:

```yaml
# seeds/demo.yaml
_meta:
  version: "1.0"
  description: "Demo seed data"

# Optional: include other seed files (processed in order)
_includes:
  - 01-users.yaml
  - 02-accounts.yaml

households:
  - seed_key: demo-household
    display_name: "Demo Household"

members:
  - seed_key: alice
    household: demo-household  # Reference by seed_key
    user_id: "d6fde044-..."    # Literal UUID for external IDs
    role: admin

transactions:
  - seed_key: groceries-jan-5
    account: joint-checking
    amount: -125.50
    description: "Costco Weekly Shopping"
```

The loader:
1. Parses the YAML file
2. Processes `_includes` files recursively (relative to parent file)
3. Looks up registered SeedSpec classes by entity type
4. Creates SeedSpec instances with type coercion
5. Returns a SeedPlan with specs in dependency order
"""

from pathlib import Path

from pattern_stack.atoms.seeding.loaders._errors import SeedFileError, parse_yaml
from pattern_stack.atoms.seeding.spec import SeedPlan, SeedSpec, spec_from_dict

# Registry of entity type -> SeedSpec class
# Apps register their specs here
_SPEC_REGISTRY: dict[str, type[SeedSpec]] = {}


def register_spec(entity_type: str, spec_class: type[SeedSpec]) -> None:
    """Register a SeedSpec class for an entity type.

    Called by apps to register their seed spec classes:

        from app.backend.seeds import HouseholdSeed
        register_spec("households", HouseholdSeed)

    Args:
        entity_type: The key used in YAML files (e.g., "households")
        spec_class: The SeedSpec subclass to instantiate
    """
    _SPEC_REGISTRY[entity_type] = spec_class


def get_registered_specs() -> dict[str, type[SeedSpec]]:
    """Get all registered spec classes.

    Returns:
        Dictionary of entity_type -> SeedSpec class
    """
    return dict(_SPEC_REGISTRY)


def _process_entities(
    data: dict[str, list[dict[str, object]]],
    specs: dict[str, type[SeedSpec]],
    plan: SeedPlan,
    source: str | Path | None = None,
) -> None:
    """Process entity types from parsed data into a SeedPlan.

    Args:
        data: Parsed YAML/JSON data
        specs: Mapping of entity_type -> SeedSpec class
        plan: SeedPlan to add specs to
        source: Optional source file for error messages
    """
    source_name = Path(source).name if source else "seed data"

    for entity_type, items in data.items():
        # Skip metadata section
        if entity_type.startswith("_"):
            continue

        if entity_type not in specs:
            raise SeedFileError(
                f"Unknown entity type '{entity_type}' in '{source_name}'. "
                f"Registered types: {list(specs.keys())}. "
                "Register specs with register_spec() before loading."
            )

        spec_class = specs[entity_type]

        if not isinstance(items, list):
            raise SeedFileError(
                f"Entity type '{entity_type}' in '{source_name}' must be a list, "
                f"got {type(items).__name__}"
            )

        for item in items:
            if not isinstance(item, dict):
                raise SeedFileError(
                    f"Each item in '{entity_type}' must be a dict, "
                    f"got {type(item).__name__}"
                )

            if "seed_key" not in item:
                raise SeedFileError(
                    f"Missing 'seed_key' in '{entity_type}' item: {item}"
                )

            spec = spec_from_dict(spec_class, item)
            plan.add(spec)


def _process_includes(
    data: dict[str, object],
    base_path: Path,
    specs: dict[str, type[SeedSpec]],
    plan: SeedPlan,
    visited: set[Path] | None = None,
) -> None:
    """Process _includes directive, loading included files recursively.

    Args:
        data: Parsed YAML data that may contain _includes
        base_path: Directory to resolve relative include paths from
        specs: Mapping of entity_type -> SeedSpec class
        plan: SeedPlan to add specs to
        visited: Set of already-visited paths (for cycle detection)
    """
    if visited is None:
        visited = set()

    includes = data.get("_includes", [])
    if not includes:
        return

    if not isinstance(includes, list):
        raise SeedFileError(
            f"_includes must be a list, got {type(includes).__name__}"
        )

    for include_file in includes:
        if not isinstance(include_file, str):
            raise SeedFileError(
                f"_includes items must be strings, got {type(include_file).__name__}"
            )

        include_path = (base_path / include_file).resolve()

        # Check for circular includes
        if include_path in visited:
            raise SeedFileError(
                f"Circular include detected: {include_file} already included"
            )

        if not include_path.exists():
            raise SeedFileError(
                f"Included file not found: {include_file} "
                f"(resolved to {include_path})"
            )

        visited.add(include_path)

        # Load and process the included file
        with open(include_path, encoding="utf-8") as f:
            include_data = parse_yaml(f.read(), source=include_path)

        # Recursively process any nested includes first
        _process_includes(
            include_data, include_path.parent, specs, plan, visited
        )

        # Then process entities from this included file
        _process_entities(include_data, specs, plan, source=include_path)


def load_yaml(path: Path) -> SeedPlan:
    """Load a YAML seed file into a SeedPlan.

    Supports `_includes` directive to compose multiple seed files:

    ```yaml
    _includes:
      - 01-users.yaml
      - 02-accounts.yaml
    ```

    Included files are resolved relative to the parent file's directory
    and processed in order. Circular includes are detected and rejected.

    Args:
        path: Path to the YAML file

    Returns:
        SeedPlan with loaded specs

    Raises:
        SeedFileError: If entity type not registered or invalid format
    """
    path = Path(path).resolve()

    with open(path, encoding="utf-8") as f:
        data = parse_yaml(f.read(), source=path)

    plan = SeedPlan(source_file=str(path))
    visited: set[Path] = {path}

    # Process includes first (they come before entities in the main file)
    _process_includes(data, path.parent, _SPEC_REGISTRY, plan, visited)

    # Then process entities in the main file
    _process_entities(data, _SPEC_REGISTRY, plan, source=path)

    return plan


def load_yaml_with_specs(path: Path, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Load a YAML file with explicit spec mapping.

    Alternative to global registry - pass specs directly:

        plan = load_yaml_with_specs("seeds/demo.yaml", {
            "households": HouseholdSeed,
            "members": MemberSeed,
        })

    Args:
        path: Path to the YAML file
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with loaded specs
    """
    with open(path, encoding="utf-8") as f:
        data = parse_yaml(f.read(), source=path)

    plan = SeedPlan(source_file=str(path))
    _process_entities(data, specs, plan, source=path)
    return plan


def parse_yaml_string(content: str, specs: dict[str, type[SeedSpec]]) -> SeedPlan:
    """Parse YAML content from a string.

    Useful for testing or programmatic seed generation.

    Args:
        content: YAML content as string
        specs: Mapping of entity_type -> SeedSpec class

    Returns:
        SeedPlan with parsed specs
    """
    data = parse_yaml(content)
    plan = SeedPlan()
    _process_entities(data, specs, plan)
    return plan
