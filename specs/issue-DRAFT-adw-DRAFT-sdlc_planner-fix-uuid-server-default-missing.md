# Bug: UUID Primary Keys Missing server_default in Pattern Stack Models

## Metadata
issue_number: `DRAFT`
adw_id: `DRAFT`
issue_json: `{"title": "UUID Primary Keys Missing server_default", "body": "Pattern Stack models with UUID primary keys are missing server_default=text('gen_random_uuid()') which causes event persistence failures and schema inconsistencies when tables are created via Base.metadata.create_all() instead of migrations."}`

## Bug Description
Pattern Stack has two critical locations where UUID primary keys are missing `server_default=text("gen_random_uuid()")`:

1. **SystemEvent.id** in `pattern_stack/atoms/shared/events/models.py:45`
2. **UUIDMixin.id** in `pattern_stack/atoms/data/mixins.py:32-36`

**Symptoms:**
- SQLAlchemy warning: "Column 'system_events.id' is marked as a member of the primary key... but has no Python-side or server-side default generator"
- Event persistence fails with: `asyncpg.exceptions.UndefinedTableError: relation "system_events" does not exist`
- Background async tasks crash when trying to save events
- Discrepancy between migration schema (correct) and ORM model schema (incorrect)

**Expected Behavior:**
- UUID primary keys should have both Python-side (`default=uuid.uuid4`) AND database-side (`server_default=text("gen_random_uuid()")`) defaults
- Tables created via `Base.metadata.create_all()` should have `DEFAULT gen_random_uuid()` in the schema
- Event persistence should work regardless of how tables are created

**Actual Behavior:**
- Only Python-side defaults exist
- Tables created via ORM lack database-level UUID generation
- Event persistence fails in demo applications that don't use migrations

## Problem Statement
Pattern Stack's UUID primary key implementation relies solely on Python-side defaults (`default=uuid.uuid4`), missing PostgreSQL's native `gen_random_uuid()` function as `server_default`. This causes:

1. Schema inconsistency between migrations (which include server_default) and ORM-created tables (which don't)
2. Event persistence failures when EventPattern emits events to DatabaseEventStore
3. Potential failures for bulk operations or direct SQL inserts that bypass the ORM

The issue was discovered when running the finance_tracker demo application, which creates tables via `Base.metadata.create_all()` and immediately starts emitting events through state transitions.

## Solution Statement
Add `server_default=text("gen_random_uuid()")` to both:
1. `SystemEvent.id` in the events model
2. `UUIDMixin.id` in the base mixin (affects all Pattern Stack models)

This ensures UUID generation works at both the application layer (Python) and database layer (PostgreSQL), providing defense-in-depth and consistency between migration-created and ORM-created schemas.

## Steps to Reproduce
1. Create a new Pattern Stack application (like finance_tracker)
2. Initialize database schema using `Base.metadata.create_all()` instead of Alembic migrations
3. Create a model with EventPattern that emits state transitions
4. Trigger a state transition (e.g., `transaction.transition_to("active")`)
5. Observe SQLAlchemy warning about missing default generator
6. Observe async task exception about system_events table not existing
7. Verify: `docker exec pattern-stack-postgres psql -U pattern_stack -d <dbname> -c "\d system_events"` shows no DEFAULT on id column

## Root Cause Analysis
**Root Cause 1: SystemEvent.id**
- Location: `pattern_stack/atoms/shared/events/models.py:45`
- Problem: Uses `Column(PostgresUUID(as_uuid=True), primary_key=True, nullable=False)` with no server_default
- Migration has it correct: Alembic migration `c75cea6cd8e3` includes `server_default=text("gen_random_uuid()")`
- Impact: Model and migration schemas diverge; ORM-created tables lack UUID generation

**Root Cause 2: UUIDMixin.id**
- Location: `pattern_stack/atoms/data/mixins.py:32-36`
- Problem: Uses `mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)` with only Python-side default
- Affected: ALL models inheriting from UUIDMixin, BaseModel, or BasePattern
  - User, AuthToken, LoginAttempt, Session, RefreshToken
  - Household, FinanceUser, Account, Transaction, Category (finance_tracker)
  - Any custom pattern models
- Impact: Every Pattern Stack model has this vulnerability

**Why It Wasn't Caught:**
- Tests likely use migrations (which have the fix)
- Tests may mock event persistence
- No E2E test creates tables via ORM + emits events in one flow
- SQLAlchemy warnings may have been ignored

## Relevant Files
Use these files to fix the bug:

- **`pattern_stack/atoms/shared/events/models.py:45`** - SystemEvent.id column definition needs server_default
- **`pattern_stack/atoms/data/mixins.py:32-36`** - UUIDMixin.id needs server_default (affects all models)
- **`alembic/versions/c75cea6cd8e3_create_initial_systemevent_table.py:46-50`** - Reference for correct server_default usage
- **`pattern_stack/atoms/data/database.py`** - For understanding Base.metadata.create_all() behavior
- **`pattern_stack/atoms/shared/events/backends/database.py`** - DatabaseEventStore that tries to persist events

### New Files
- **`pattern_stack/__tests__/atoms/shared/events/test_event_table_creation.py`** - Test for SystemEvent table creation via ORM + event persistence
- **`pattern_stack/__tests__/atoms/data/test_uuid_mixin_table_creation.py`** - Test for UUIDMixin models created via ORM

## Step by Step Tasks
IMPORTANT: Execute every step in order, top to bottom.

### 1. Fix UUIDMixin.id to include server_default
- Read `pattern_stack/atoms/data/mixins.py`
- Locate the `UUIDMixin.id` property (lines 29-36)
- Add `server_default=text("gen_random_uuid()")` to the mapped_column call
- Ensure the import `from sqlalchemy import text` exists at the top
- Keep the existing `default=uuid.uuid4` for Python-side compatibility
- This fix affects ALL Pattern Stack models (BaseModel, BasePattern, and everything that inherits from them)

### 2. Fix SystemEvent.id to include server_default
- Read `pattern_stack/atoms/shared/events/models.py`
- Locate the `SystemEvent.id` column definition (line 45)
- Add `server_default=text("gen_random_uuid()")` to the Column definition
- Verify the import `from sqlalchemy import text` exists (it should be on line 11)
- This brings the model in line with the migration definition

### 3. Create test for SystemEvent table creation and event persistence
- Create new file `pattern_stack/__tests__/atoms/shared/events/test_event_table_creation.py`
- Test should:
  - Create tables using `Base.metadata.create_all()` (not migrations)
  - Create a simple EventPattern model
  - Trigger a state transition that emits an event
  - Verify the event is persisted to system_events table
  - Verify the id column has a value (UUID was generated)
  - Check PostgreSQL schema: `SELECT column_default FROM information_schema.columns WHERE table_name='system_events' AND column_name='id'` should return `gen_random_uuid()`
- This test validates SystemEvent fix and prevents regression

### 4. Create test for UUIDMixin models with ORM table creation
- Create new file `pattern_stack/__tests__/atoms/data/test_uuid_mixin_table_creation.py`
- Test should:
  - Create a test model inheriting from Base and UUIDMixin
  - Create tables using `Base.metadata.create_all()` (not migrations)
  - Insert a record WITHOUT providing an id
  - Verify the record has an id (UUID was generated by database)
  - Check PostgreSQL schema for the DEFAULT clause
- This test validates UUIDMixin fix and prevents regression

### 5. Run validation commands to verify bug is fixed
- Execute all commands listed in the `Validation Commands` section
- Ensure zero errors and zero warnings about missing default generators
- Verify finance_tracker demo runs without async task exceptions

## Validation Commands
Execute every command to validate the bug is fixed with zero regressions.

### Reproduce Bug (Before Fix)
```bash
# Checkout current buggy version
git stash

# Reset database
cd examples/finance_tracker
make db-reset

# Run demo - should see warnings and async task errors
make demo-seed 2>&1 | grep -E "SAWarning|UndefinedTableError|no Python-side or server-side default"
```

### Verify Fix (After Fix)
```bash
# Apply fixes
git stash pop

# Reset database with clean schema
cd examples/finance_tracker
make db-reset

# Run demo - should complete without warnings or errors
make demo-seed 2>&1 | grep -E "SAWarning|UndefinedTableError|no Python-side or server-side default"
# Should return nothing (no matches)

# Verify database schema has DEFAULT
docker exec pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -c "SELECT column_default FROM information_schema.columns WHERE table_name='system_events' AND column_name='id';"
# Should show: gen_random_uuid()
```

### Run Tests
```bash
# Run new tests for event table creation
uv run pytest pattern_stack/__tests__/atoms/shared/events/test_event_table_creation.py -v

# Run new tests for UUID mixin
uv run pytest pattern_stack/__tests__/atoms/data/test_uuid_mixin_table_creation.py -v

# Run all existing tests to ensure no regressions
uv run pytest pattern_stack/__tests__/ -v --tb=short

# Run type checking
make typecheck

# Run linting
make lint
```

### Validate Finance Tracker Demo
```bash
# Full end-to-end validation
cd examples/finance_tracker
make db-reset
make demo-seed

# Verify no warnings or errors in output
# Verify all patterns work correctly
# Verify events are being persisted (check database)
docker exec pattern-stack-postgres psql -U pattern_stack -d finance_tracker_demo -c "SELECT COUNT(*) FROM system_events;"
# Should show events were created
```

## Notes
- This bug affects the entire Pattern Stack framework, not just one application
- The finance_tracker demo application successfully identified this issue - kudos to the demo for exercising real-world patterns
- Both fixes are minimal and surgical - just adding server_default where it should have always been
- No new dependencies required - `text()` is already imported from sqlalchemy
- The migration file already has this correct - we're just bringing the models in line with migrations
- After this fix, Pattern Stack models will work correctly whether tables are created via migrations OR via Base.metadata.create_all()
- This provides defense-in-depth: UUID generation works at both application and database layers
