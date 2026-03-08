# Testing Patterns

## Quick Start
```bash
make test              # All tests, 80% coverage minimum
make test-unit         # Unit only
make test-integration  # Integration only
make test-fast         # Skip slow tests
make ci                # Full pipeline: format + lint + typecheck + validate + test
```

---

## Test Markers

| Marker | Purpose | DB Required |
|--------|---------|-------------|
| `@pytest.mark.unit` | Fast, isolated tests | No (or in-memory) |
| `@pytest.mark.integration` | Tests with real dependencies | Usually |
| `@pytest.mark.postgres` | Requires PostgreSQL container | Yes |
| `@pytest.mark.slow` | Takes > 1 second | Varies |
| `@pytest.mark.benchmark` | Performance benchmarks | Varies |
| `@pytest.mark.architecture` | Architecture validation | No |
| `@pytest.mark.minio` | MinIO storage tests | Yes (services-up) |
| `@pytest.mark.redis` | Redis tests | Yes |
| `@pytest.mark.security` | Security tests | No |

---

## Database Fixtures

### Function-Scoped (Default — Use This)
```python
@pytest.mark.unit
async def test_something(db: AsyncSession):
    """Fresh database for each test. Tables created/dropped per test."""
    user = User(email="test@example.com")
    db.add(user)
    await db.commit()
```

### Module-Scoped (Performance)
```python
@pytest.mark.integration
async def test_bulk(shared_db: AsyncSession):
    """Shared across module. Faster but requires manual cleanup."""
    ...
```

### Available Fixtures
| Fixture | Scope | Use When |
|---------|-------|----------|
| `db` | function | Complete isolation (default) |
| `shared_db` | module | Performance-critical tests |
| `sync_session` | function | Synchronous code testing |
| `app` | function | FastAPI test app with DB override |
| `client` | function | TestClient for HTTP requests |
| `reset_singletons` | function (autouse) | Auto-resets DB/session singletons |
| `reset_event_store` | function | Resets event store for isolation |

---

## Factories

### BaseFactory (Sync)
```python
from pattern_stack.testing.factories import BaseFactory
import factory

class UserFactory(BaseFactory):
    class Meta:
        model = User

    email = factory.Faker("email")
    display_name = factory.Faker("name")
    actor_type = "user"

# Usage
user = UserFactory.build()         # In-memory only
user = UserFactory.create()        # Persisted to DB
users = UserFactory.build_batch(5) # 5 in-memory objects
```

### AsyncFactory (Async — Preferred)
```python
from pattern_stack.testing.factories import AsyncFactory

class JobFactory(AsyncFactory):
    class Meta:
        model = Job

    job_type = "develop.run"
    input_data = factory.LazyFunction(lambda: {"repo": "test"})

# Usage
job = await JobFactory.create_async(db)
jobs = await JobFactory.create_batch_async(db, 10)
job = await JobFactory.create_async(db, job_type="custom.type")
```

### TimestampedFactory
```python
from pattern_stack.testing.factories import TimestampedFactory

class AuditFactory(TimestampedFactory):
    class Meta:
        model = AuditLog
    # created_at and updated_at auto-generated
```

### Pattern Factory (Dynamic Patterns for Testing)
```python
from pattern_stack.testing.patterns import pattern_factory

# Create test pattern with unique table name (avoids mapper conflicts)
TestPattern = pattern_factory(
    "TestPattern",
    __tablename__="test_patterns",
    name=Field(str, required=True),
    status=Field(str, default="draft"),
)
```

---

## Testing by Layer

### Testing Features (Services)
```python
@pytest.mark.unit
async def test_service_create(db):
    service = JobService()
    job = await service.create(db, JobCreate(
        job_type="test.job",
        input_data={"key": "value"},
    ))
    assert job.id is not None
    assert job.job_type == "test.job"
    assert job.state == "pending"  # EventPattern initial_state

@pytest.mark.unit
async def test_service_list(db):
    service = JobService()
    # Create test data
    for i in range(5):
        await service.create(db, JobCreate(job_type=f"type.{i}"))

    items, total = await service.list(db, offset=0, limit=3)
    assert len(items) == 3
    assert total == 5

@pytest.mark.unit
async def test_state_transition(db):
    job = await JobFactory.create_async(db)
    assert job.state == "pending"

    job.transition_to("running")
    await db.commit()
    assert job.state == "running"

@pytest.mark.unit
async def test_invalid_transition(db):
    job = await JobFactory.create_async(db)
    with pytest.raises(InvalidStateTransitionError):
        job.transition_to("completed")  # pending → completed not allowed
```

### Testing Molecules (Entities/Workflows)
```python
from unittest.mock import AsyncMock, MagicMock

@pytest.mark.unit
async def test_entity_composition(db):
    """Test entity composes multiple services correctly."""
    entity = JobEntity(db)
    job = await entity.create_job("test.type", {"input": "data"})
    run = await entity.start_phase(job.id, "understand", "claude-opus")

    result = await entity.get_job_with_runs(job.id)
    assert result["job"].id == job.id
    assert len(result["runs"]) == 1

@pytest.mark.unit
async def test_workflow_with_mocked_runner(db):
    """Mock external dependencies, test orchestration logic."""
    mock_pool = MagicMock(spec=RunnerPool)
    mock_runner = AsyncMock()
    mock_runner.run.return_value = "phase result"
    mock_pool.get_runner.return_value = mock_runner

    workflow = DevelopWorkflow(db, mock_pool, AutoApproveGateHandler())
    job = await JobFactory.create_async(db)
    result = await workflow.run(job)

    assert result.state == "completed"
    assert mock_pool.get_runner.call_count == 5
```

### Testing Organisms (Routers)
```python
@pytest.mark.integration
async def test_create_endpoint(client):
    response = client.post("/api/v1/jobs/", json={
        "job_type": "test.job",
        "input_data": {"key": "value"},
    })
    assert response.status_code == 201
    data = response.json()
    assert data["job_type"] == "test.job"
    assert data["state"] == "pending"

@pytest.mark.integration
async def test_not_found(client):
    response = client.get(f"/api/v1/jobs/{uuid4()}")
    assert response.status_code == 404

@pytest.mark.integration
async def test_cancel_invalid_state(client, db):
    job = await JobFactory.create_async(db, state="completed")
    response = client.post(f"/api/v1/jobs/{job.id}/cancel")
    assert response.status_code == 409  # Conflict
```

---

## Architecture Validation Tests

```bash
# Run architecture validation
pytest --validate-architecture
pytest --validate-architecture --architecture-strict  # Failures = test failures

# CLI
make validate
```

Validates:
- No upward imports (features → molecules)
- No cross-feature imports
- Files in correct layer
- Naming conventions (Service, API, Workflow suffixes)

---

## Async Configuration

```ini
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
```

No need for `@pytest.mark.asyncio` in most cases — auto mode handles it.

---

## Coverage

- **Minimum**: 80% (enforced via `--cov-fail-under=80`)
- **Excluded**: `__repr__`, `raise NotImplementedError`, `if TYPE_CHECKING:`, `pragma: no cover`
- **Reports**: Terminal + HTML (`htmlcov/index.html`) + XML

```bash
make coverage-report  # Generate and open HTML report
```

---

## Common Patterns

### Reset Singletons Between Tests
```python
@pytest.fixture(autouse=True)
def reset_all():
    yield
    reset_cache()
    reset_jobs()
    reset_event_store()
```

### Mock Event Store
```python
@pytest.fixture
async def mock_events():
    store = get_event_store()  # Memory backend in tests
    yield store
    reset_event_store()
```

### Permission Testing
```python
@pytest.fixture
def admin_viewer():
    return MagicMock(is_superuser=True, id=uuid4())

@pytest.fixture
def regular_user():
    return MagicMock(is_superuser=False, id=uuid4())
```
