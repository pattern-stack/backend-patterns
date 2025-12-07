"""SeedSpec - Base class for seed specifications.

A SeedSpec is a declarative definition of an entity to be seeded.
It handles:
- Reference resolution (other entities by seed_key, not UUID)
- Idempotency (check registry before creating)
- API facade integration (call the proper create method)
- State transitions (optional finalize/activate flags)

Each Pattern model gets a corresponding SeedSpec class, either:
- Auto-generated via the generator module
- Hand-written for complex domain logic
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, fields
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any, ClassVar, get_type_hints
from uuid import UUID

if TYPE_CHECKING:
    from pattern_stack.atoms.seeding.context import SeedContext


@dataclass
class SeedSpec(ABC):
    """Base class for all seed specifications.

    Each concrete SeedSpec represents one entity to be created. The seed_key
    is required and used for:
    - Idempotency (skip if already seeded)
    - References from other specs

    Subclasses must implement:
    - entity_type: Class variable naming the target entity
    - create(ctx): Method that creates the entity via API facade

    Example:
        @dataclass
        class HouseholdSeed(SeedSpec):
            entity_type: ClassVar[str] = "Household"

            display_name: str
            email: str | None = None

            async def create(self, ctx: SeedContext) -> UUID:
                from app.backend.organisms import Household

                api = Household(ctx.db, ctx.user_id)
                result = await api.create_household(
                    HouseholdCreate(display_name=self.display_name, email=self.email)
                )
                return UUID(result["household"]["id"])
    """

    # Required: unique identifier for this seed
    seed_key: str

    # Class variable: name of the entity type (e.g., "Household", "Transaction")
    entity_type: ClassVar[str] = ""

    @abstractmethod
    async def create(self, ctx: "SeedContext") -> UUID:
        """Create the entity via the API facade.

        This method should:
        1. Build the appropriate Create schema from self's fields
        2. Resolve any references using ctx.resolve(seed_key)
        3. Call the API facade's create method
        4. Return the created entity's UUID

        Args:
            ctx: The seed context with db session and refs

        Returns:
            UUID of the created entity
        """
        ...

    async def resolve(self, ctx: "SeedContext") -> UUID:
        """Resolve this spec: find existing or create new entity.

        This is the main entry point for processing a seed spec.
        It handles idempotency via the registry.

        Args:
            ctx: The seed context

        Returns:
            UUID of the entity (existing or newly created)
        """
        from pattern_stack.atoms.seeding.registry import SeedRegistry

        # Check if already seeded
        existing_id = await SeedRegistry.lookup(ctx.db, self.seed_key)
        if existing_id is not None:
            ctx.record_skipped(self.seed_key)
            ctx.register_ref(self.seed_key, existing_id)
            return existing_id

        # Create via API facade
        try:
            entity_id = await self.create(ctx)

            # Register in seed registry
            await SeedRegistry.register(
                ctx.db,
                seed_key=self.seed_key,
                entity_type=self.entity_type,
                entity_id=entity_id,
                source_file=ctx.source_file,
                seeded_by="service_account",
            )

            ctx.record_created(self.seed_key, entity_id)
            return entity_id

        except Exception as e:
            ctx.record_error(self.seed_key, str(e))
            raise

    # =========================================================================
    # Reference Helpers
    # =========================================================================

    def resolve_ref(
        self, ctx: "SeedContext", ref_value: str | UUID | None
    ) -> UUID | None:
        """Resolve a reference field that might be a seed_key or UUID.

        Handles three cases:
        - None: returns None
        - UUID: returns as-is
        - str: resolves via ctx.resolve(seed_key)

        Args:
            ctx: The seed context
            ref_value: The value to resolve

        Returns:
            UUID or None
        """
        if ref_value is None:
            return None
        if isinstance(ref_value, UUID):
            return ref_value
        # It's a string seed_key
        return ctx.resolve(ref_value)

    def resolve_ref_required(self, ctx: "SeedContext", ref_value: str | UUID) -> UUID:
        """Resolve a required reference field.

        Args:
            ctx: The seed context
            ref_value: The value to resolve (must not be None)

        Returns:
            UUID

        Raises:
            ValueError: If ref_value is None
            KeyError: If seed_key not found
        """
        result = self.resolve_ref(ctx, ref_value)
        if result is None:
            raise ValueError(f"Required reference is None in {self.seed_key}")
        return result


@dataclass
class SeedPlan:
    """A collection of seed specs to be executed in order.

    Handles dependency ordering: entities are processed in the order
    defined in the plan, so dependencies must come before dependents.

    Attributes:
        specs: List of seed specs to process
        source_file: Optional source file path for tracking

    Usage:
        plan = SeedPlan(specs=[
            HouseholdSeed(seed_key="demo", display_name="Demo Household"),
            MemberSeed(seed_key="alice", household="demo", user_id=..., role="admin"),
        ])
        await plan.execute(ctx)
    """

    specs: list[SeedSpec] = field(default_factory=list)
    source_file: str | None = None

    async def execute(self, ctx: "SeedContext") -> None:
        """Execute all specs in order.

        Args:
            ctx: The seed context
        """
        for spec in self.specs:
            await spec.resolve(ctx)

    def add(self, spec: SeedSpec) -> "SeedPlan":
        """Add a spec to the plan.

        Args:
            spec: The seed spec to add

        Returns:
            self for chaining
        """
        self.specs.append(spec)
        return self

    def extend(self, specs: list[SeedSpec]) -> "SeedPlan":
        """Add multiple specs to the plan.

        Args:
            specs: List of seed specs to add

        Returns:
            self for chaining
        """
        self.specs.extend(specs)
        return self


# =============================================================================
# Type conversion helpers for loading from YAML/JSON
# =============================================================================


def coerce_value(value: Any, target_type: type) -> Any:
    """Coerce a loaded value to the target type.

    Handles common conversions from YAML/JSON types:
    - str → UUID
    - str → Decimal
    - str → date
    - int/float → Decimal

    Args:
        value: The value from YAML/JSON
        target_type: The expected Python type

    Returns:
        Converted value
    """
    if value is None:
        return None

    # Handle Union types (e.g., str | UUID, Optional[str])
    origin = getattr(target_type, "__origin__", None)
    if origin is type(None):
        return None

    # Handle Union types
    import types

    if origin is types.UnionType or (
        origin is not None and str(origin) == "typing.Union"
    ):
        args = getattr(target_type, "__args__", ())
        # Filter out NoneType
        inner_types = [a for a in args if a is not type(None)]
        if inner_types:
            # Try each type in the union
            for inner_type in inner_types:
                try:
                    result = coerce_value(value, inner_type)
                    if result is not None:
                        return result
                except (ValueError, TypeError):
                    continue
            # Fall back to first non-None type
            target_type = inner_types[0]

    # Check if already correct type (only for simple types, not subscripted generics)
    try:
        if isinstance(value, target_type):
            return value
    except TypeError:
        # Can't use isinstance with subscripted generics, skip this check
        pass

    # UUID from string
    if target_type is UUID:
        return UUID(value) if isinstance(value, str) else value

    # Decimal from string/number
    if target_type is Decimal:
        return Decimal(str(value))

    # date from string (YYYY-MM-DD)
    if target_type is date:
        if isinstance(value, str):
            return date.fromisoformat(value)
        return value

    # Default: return as-is and let Pydantic handle validation
    return value


def spec_from_dict(spec_class: type[SeedSpec], data: dict[str, Any]) -> SeedSpec:
    """Create a SeedSpec instance from a dictionary.

    Handles type coercion for UUID, Decimal, date fields.

    Args:
        spec_class: The SeedSpec subclass to instantiate
        data: Dictionary of field values

    Returns:
        Instantiated SeedSpec
    """
    # Get type hints for the class
    hints = get_type_hints(spec_class)

    # Coerce values to correct types
    coerced = {}
    for f in fields(spec_class):
        if f.name in data:
            target_type = hints.get(f.name, str)
            coerced[f.name] = coerce_value(data[f.name], target_type)
        elif f.default is not f.default_factory:
            # Has a default, don't include
            pass

    return spec_class(**coerced)
