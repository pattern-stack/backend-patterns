# BE-65: Reference Number Sequences — Implementation Guide

This guide equips an engineer to implement BE-65: Replace app-side UUID-based `reference_number` generation with database-backed sequences for guaranteed uniqueness, while remaining SQLite-friendly for tests.

## Summary
- Problem: UUID-hex `reference_number` collisions under high concurrency/tests.
- Goal: Use DB sequences (Postgres) with a safe SQLite fallback; keep format predictable and column-safe.
- Target format: `{PREFIX}-{YEAR}-{SEQ_PADDED}` (example: `SKU-2025-000123`), bounded by 50 chars.

## Scope
- Patterns impacted: ActorPattern, CatalogPattern, CategoricalPattern, RelationalPattern, and any pattern using `reference_number`.
- Where to generate: Service layer before insert (async) via `ensure_reference_number`, not in model `__init__`.
- Backward compatibility: Existing rows unchanged; new rows use sequences.

## Design Decisions
- Sequence scope: Per-table sequence named `{table_name}_ref_seq`.
- Prefix source: `Pattern.reference_prefix` (existing); default per pattern (ACT, SKU, CAT, REL).
- Year source: `datetime.now(UTC).year`.
- Postgres: Use `CREATE SEQUENCE IF NOT EXISTS` + `SELECT nextval('…')` (atomic, unique).
- SQLite: Use a tiny `reference_counters` table with an UPSERT that atomically increments and returns the value.
- Column length safety: Dynamically adjust numeric padding to respect column `String(50)`.

## Files To Add/Modify
- New: `pattern_stack/core/reference_numbers.py` (utilities for sequences, formatting, dialect handling).
- New or modify: `pattern_stack/atoms/patterns/mixins.py` (or extend `base.py`) to add `ReferenceNumberMixin` with `ensure_reference_number`.
- Modify: `pattern_stack/atoms/patterns/services/base.py` to call `ensure_reference_number` in `create` and `bulk_create`.
- Modify: Remove/deprecate direct `_generate_reference_number()` calls in:
  - `pattern_stack/atoms/patterns/actor.py`
  - `pattern_stack/atoms/patterns/catalog.py`
  - `pattern_stack/atoms/patterns/categorical.py`
  - `pattern_stack/atoms/patterns/relational.py`
- New: Alembic migration `alembic/versions/<timestamp>_add_reference_sequences.py` (Postgres only; optional pre-creation).
- Tests: Add generator and service tests under `pattern_stack/__tests__/atoms/patterns/`.

## Step-by-Step Implementation

1) Add reference number utilities
- Create `pattern_stack/core/reference_numbers.py` with:
  - `async def ensure_pg_sequence(session, seq_name: str) -> None`
    - Executes `CREATE SEQUENCE IF NOT EXISTS {seq_name}` (Postgres only).
  - `async def next_pg_value(session, seq_name: str) -> int`
    - Executes `SELECT nextval('{seq_name}')`.
  - `async def next_sqlite_value(session, key: str) -> int`
    - Ensures `reference_counters(key TEXT PRIMARY KEY, value INTEGER NOT NULL)` exists.
    - Uses single-statement UPSERT that returns incremented value:
      `INSERT INTO reference_counters(key, value) VALUES (:key, 1)
       ON CONFLICT(key) DO UPDATE SET value = reference_counters.value + 1
       RETURNING value;`
  - `def format_reference(prefix: str, year: int, n: int, max_len: int = 50) -> str`
    - Builds `{prefix}-{year}-{n:06d}`; decreases pad width if needed to stay ≤ `max_len`.
  - `async def next_reference_number(session, model_cls) -> str`
    - Detects dialect (`session.bind.dialect.name`).
    - Computes `table_name = model_cls.__tablename__` and `prefix` from model `Pattern.reference_prefix` (fallback defaults).
    - Postgres: `ensure_pg_sequence(f"{table_name}_ref_seq")` then `next_pg_value`.
    - SQLite: `next_sqlite_value(key=table_name)`.
    - Returns formatted reference.

2) Add `ReferenceNumberMixin`
- In `pattern_stack/atoms/patterns/mixins.py` (or `base.py` if preferred):
  - Provide `reference_number: Mapped[str]` field (if not already in each pattern) or leave in concrete classes but add behavior here.
  - Implement `async def ensure_reference_number(self, db: AsyncSession) -> None`:
    - If `self.reference_number` is falsy/unset, call `next_reference_number(db, type(self))` and assign.
  - Optionally: classmethod `reference_prefix()` that reads `Pattern.reference_prefix` with sensible defaults.

3) Integrate into services
- Update `pattern_stack/atoms/patterns/services/base.py`:
  - In `create()`: before `db.add(obj)`, if `hasattr(obj, "ensure_reference_number")`: `await obj.ensure_reference_number(db)`.
  - In `bulk_create()`: loop objects and `await obj.ensure_reference_number(db)` before `db.add_all(objects)`.
- Verify `pattern_stack/atoms/patterns/services.py` (EventService) already calls `ensure_reference_number` and keep it.

4) Remove app-side generation in constructors
- In each concrete pattern (`actor.py`, `catalog.py`, `categorical.py`, `relational.py`):
  - Stop creating `reference_number` in `__init__` via `_generate_reference_number()`.
  - Keep `_generate_reference_number()` only if used in tests, but not in production path.

5) Alembic migration (recommended but not required)
- Create `alembic/versions/<timestamp>_add_reference_sequences.py`:
  - In `upgrade()`:
    - If dialect is Postgres: for each known concrete table (e.g., `categories`, `finance_users`, `accounts`, etc.),
      execute `CREATE SEQUENCE IF NOT EXISTS {table}_ref_seq;`.
  - In `downgrade()`: optionally `DROP SEQUENCE IF EXISTS {table}_ref_seq;` (safe to keep sequences too).
- Note: Even without pre-creation, runtime lazy creation in code is fine.

6) Testing
- Generator unit tests (SQLite):
  - Initialize in-memory `aiosqlite` engine + `AsyncSession`.
  - Call `next_reference_number` many times (including concurrent tasks) and assert uniqueness and monotonic increase of the numeric portion.
- Generator unit tests (Postgres, mark `postgres`):
  - Validate `ensure_pg_sequence` + `next_pg_value` and formatting. Skip locally if PG unavailable; run in CI.
- Service integration tests:
  - Through `BaseService.create` and `bulk_create`:
    - Assert `reference_number` starts with correct prefix and year.
    - Assert uniqueness over N inserts (and with concurrency if test infra permits).
    - Ensure no `IntegrityError` for duplicate `reference_number`.
- Backward compatibility tests:
  - Creating with a user-specified `reference_number` still works and remains unique.

7) Docs & notes
- Update docs (or this guide suffices) to explain:
  - Sequence-backed generation (Postgres) and SQLite fallback behavior.
  - Format, limits, and how to change prefix.
  - Annual reset is not implemented (sequence is continuous). If needed later, evolve to `{table}_{year}_ref_seq`.

## Commands & Dev Flow
- Install dev deps: `make install-dev`
- Run tests (fast): `make test-fast`
- Full tests with coverage: `make test`
- Lint/format/type-check: `make lint`, `make format`, `make type-check`
- Create migration: `make migration msg="add_reference_sequences"`
- Apply migrations: `make migrate` (ensure Postgres is up with `make db-up`)

## Risks & Mitigations
- Duplicate refs due to race: DB sequences are atomic in Postgres; SQLite UPSERT is atomic per row.
- Column length overflow: Use `format_reference` to cap at 50; adjust digit padding when prefix is long.
- Multi-worker cold start: `CREATE SEQUENCE IF NOT EXISTS` is idempotent; wrap in try/except.
- Test environment differences: SQLite fallback designed specifically for CI/local tests.

## Rollback Plan
- Code retains app-side fallback methods (if any) but not used.
- Sequences can remain in DB harmlessly if you revert code.
- If issues arise, revert service calls to `ensure_reference_number` and re-run tests.

## Acceptance Criteria
- Inserts for patterns using `reference_number` generate values via sequences on Postgres.
- SQLite tests pass using fallback counters without flakiness.
- No `IntegrityError` collisions under concurrency.
- Format `{PREFIX}-{YEAR}-{NNNNNN}` respected and length ≤ 50.
- Test suite passes with ≥80% coverage; CI green.

## Working Checklist
- [ ] Add `pattern_stack/core/reference_numbers.py` with Postgres/SQLite implementations.
- [ ] Add `ReferenceNumberMixin` and `ensure_reference_number`.
- [ ] Call `ensure_reference_number` in `BaseService.create` and `bulk_create`.
- [ ] Remove constructor-time `_generate_reference_number()` usage in patterns.
- [ ] Add Alembic migration to pre-create sequences (Postgres).
- [ ] Add unit tests for generators (SQLite and Postgres-marked).
- [ ] Add service integration tests ensuring uniqueness and format.
- [ ] Update docs and confirm length constraints.
- [ ] Run `make test`, `make lint`, `make type-check` and fix issues.
- [ ] Coordinate rollout and monitor for errors.

## Notes for Future Enhancements
- Annual sequence reset per table (requires keying by year or resetting sequences).
- Batch fetching nextvals for `bulk_create` performance if needed.
- Add metrics/logging for reference generation rates and errors.

---
Owner: BE team
Ticket: BE-65
Context: `tp show BE-65` (Linear)
