"""Seed Context - Execution context for seeding operations.

Provides:
- SYSTEM_SERVICE_ACCOUNT: Well-known UUID for service-level operations
- SeedContext: Manages database session, reference resolution, and execution state

The service account is a recognized identity that API facades can grant
elevated permissions to, without a dangerous "bypass" flag. All operations
are auditable under this identity.
"""

from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import TYPE_CHECKING, Any
from uuid import UUID

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


# Well-known service account UUID
# This is a recognized identity, not a bypass mechanism
# API facades can check for this and grant elevated permissions
SYSTEM_SERVICE_ACCOUNT = UUID("00000000-0000-0000-0000-000000000001")


def is_service_account(user_id: UUID) -> bool:
    """Check if a user_id is the system service account.

    Use this in API facades to grant elevated permissions:

        async def _require_admin(self, entity):
            if is_service_account(self.current_user_id):
                return  # Service account has admin access
            if not await entity.is_admin(self.current_user_id):
                raise PermissionDeniedError(...)

    Args:
        user_id: The user ID to check

    Returns:
        True if this is the system service account
    """
    return user_id == SYSTEM_SERVICE_ACCOUNT


@dataclass
class SeedContext:
    """Execution context for seeding operations.

    Manages:
    - Database session lifecycle
    - Reference resolution (seed_key → UUID mapping)
    - Current source file being processed
    - Dry-run mode

    Usage:
        async with SeedContext(db) as ctx:
            # References are resolved automatically
            household_id = ctx.resolve("household:demo")

            # Or use the full seeding flow
            await ctx.run_seed_file("seeds/demo.yaml")

    Attributes:
        db: Async database session
        user_id: Identity for API operations (default: service account)
        source_file: Current seed file being processed
        dry_run: If True, don't commit changes
        refs: Mapping of seed_key → UUID for reference resolution
    """

    db: "AsyncSession"
    user_id: UUID = field(default=SYSTEM_SERVICE_ACCOUNT)
    source_file: str | None = field(default=None)
    dry_run: bool = field(default=False)
    refs: dict[str, UUID] = field(default_factory=dict)

    # Statistics
    _created: int = field(default=0, init=False)
    _skipped: int = field(default=0, init=False)
    _errors: list[str] = field(default_factory=list, init=False)

    async def __aenter__(self) -> "SeedContext":
        """Enter context manager, setting up pattern context for events."""
        from pattern_stack.atoms.patterns.context import set_current_user_id

        # Set user context so events are properly attributed
        set_current_user_id(self.user_id)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        """Exit context manager, handling commit/rollback and clearing context."""
        from pattern_stack.atoms.patterns.context import clear_current_user_id

        try:
            if exc_type is not None:
                await self.db.rollback()
            elif not self.dry_run:
                await self.db.commit()
            else:
                await self.db.rollback()
        finally:
            # Always clear user context when exiting
            clear_current_user_id()

    # =========================================================================
    # Reference Resolution
    # =========================================================================

    def register_ref(self, seed_key: str, entity_id: UUID) -> None:
        """Register a seed_key → UUID mapping for reference resolution.

        Called after creating an entity to enable other specs to reference it.

        Args:
            seed_key: The seed key identifier
            entity_id: The created entity's UUID
        """
        self.refs[seed_key] = entity_id

    def resolve(self, seed_key: str) -> UUID:
        """Resolve a seed_key to its UUID.

        Raises KeyError if the reference hasn't been registered yet,
        which indicates a dependency ordering issue in the seed file.

        Args:
            seed_key: The seed key to resolve

        Returns:
            The entity UUID

        Raises:
            KeyError: If seed_key not found in refs
        """
        if seed_key not in self.refs:
            raise KeyError(
                f"Reference '{seed_key}' not found. "
                "Ensure dependencies are seeded before entities that reference them."
            )
        return self.refs[seed_key]

    def try_resolve(self, seed_key: str) -> UUID | None:
        """Try to resolve a seed_key, returning None if not found.

        Args:
            seed_key: The seed key to resolve

        Returns:
            The entity UUID or None
        """
        return self.refs.get(seed_key)

    async def load_existing_refs(self) -> int:
        """Load existing seed registry entries into refs.

        Call this before processing a seed file to enable references
        to previously-seeded entities.

        Returns:
            Number of refs loaded
        """
        # Load all registry entries
        from sqlalchemy import select

        from pattern_stack.atoms.seeding.registry import SeedRegistry

        result = await self.db.execute(select(SeedRegistry))
        entries = result.scalars().all()

        for entry in entries:
            self.refs[entry.seed_key] = entry.entity_id

        return len(entries)

    # =========================================================================
    # Seed File Processing
    # =========================================================================

    async def run_seed_file(self, file_path: str | Path) -> dict[str, Any]:
        """Process a seed file through the seeding framework.

        Supports YAML, JSON, and CSV formats based on file extension.

        Args:
            file_path: Path to the seed file

        Returns:
            Summary dict with created, skipped, errors counts
        """
        from pattern_stack.atoms.seeding.loaders import load_seed_file

        path = Path(file_path)
        self.source_file = str(path)

        # Load existing refs for cross-file references
        await self.load_existing_refs()

        # Load and process the seed file
        seed_plan = load_seed_file(path)
        await seed_plan.execute(self)

        return {
            "file": str(path),
            "created": self._created,
            "skipped": self._skipped,
            "errors": self._errors,
            "dry_run": self.dry_run,
        }

    # =========================================================================
    # Statistics
    # =========================================================================

    def record_created(self, seed_key: str, entity_id: UUID) -> None:
        """Record that an entity was created.

        Args:
            seed_key: The seed key
            entity_id: Created entity UUID
        """
        self._created += 1
        self.register_ref(seed_key, entity_id)

    def record_skipped(self, seed_key: str) -> None:
        """Record that an entity was skipped (already exists).

        Args:
            seed_key: The seed key
        """
        self._skipped += 1

    def record_error(self, seed_key: str, error: str) -> None:
        """Record an error during seeding.

        Args:
            seed_key: The seed key
            error: Error message
        """
        self._errors.append(f"{seed_key}: {error}")

    @property
    def summary(self) -> str:
        """Get a human-readable summary of the seeding operation."""
        parts = [f"Created: {self._created}", f"Skipped: {self._skipped}"]
        if self._errors:
            parts.append(f"Errors: {len(self._errors)}")
        if self.dry_run:
            parts.append("(dry-run)")
        return ", ".join(parts)
