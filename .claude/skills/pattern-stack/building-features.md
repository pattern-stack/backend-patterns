# Building Features

Features are single-model data services. One feature = one database table. Features live in the **Features layer** and can only import from **Atoms**.

## Feature Structure
```
features/
└── my_feature/
    ├── __init__.py          # Export model, service, schemas
    ├── models.py            # Pattern model (one per feature)
    ├── schemas/
    │   ├── __init__.py
    │   ├── input.py         # Create/Update Pydantic schemas
    │   └── output.py        # Response Pydantic schemas
    └── service.py           # BaseService subclass
```

---

## Step 1: Model (`models.py`)

Choose the right pattern type (see `patterns-and-fields.md` for full reference):

```python
from pattern_stack.atoms.patterns import EventPattern, Field, StatePhase
from uuid import UUID
from decimal import Decimal

class Job(EventPattern):
    __tablename__ = "jobs"

    class Pattern:
        entity = "job"
        reference_prefix = "JOB"
        initial_state = "pending"
        states = {
            "pending": ["running"],
            "running": ["completed", "failed"],
            "completed": [],
            "failed": [],
        }
        state_phases = {
            "pending": StatePhase.PENDING,
            "running": StatePhase.ACTIVE,
            "completed": StatePhase.SUCCESS,
            "failed": StatePhase.FAILURE,
        }
        emit_state_transitions = True
        track_changes = True

    # Domain fields
    job_type = Field(str, required=True, max_length=100, index=True)
    input_data = Field(dict, default=dict)
    result = Field(dict, nullable=True)
    error = Field(str, nullable=True, max_length=2000)
    started_at = Field(datetime, nullable=True)
    completed_at = Field(datetime, nullable=True)

    # Foreign keys
    triggered_by = Field(UUID, foreign_key="users.id", nullable=True, index=True)
```

### Simple BasePattern Example
```python
from pattern_stack.atoms.patterns import BasePattern, Field

class AgentRun(BasePattern):
    __tablename__ = "agent_runs"

    class Pattern:
        entity = "agent_run"
        track_changes = True

    job_id = Field(UUID, foreign_key="jobs.id", required=True, index=True)
    phase = Field(str, required=True, max_length=50)
    model_used = Field(str, max_length=100)
    tokens_used = Field(int, default=0, min=0)
    duration_ms = Field(int, nullable=True, min=0)
    artifact = Field(dict, nullable=True)
    error = Field(str, nullable=True)
```

---

## Step 2: Schemas (`schemas/`)

### Input Schemas (`input.py`)
```python
from pydantic import BaseModel, Field
from uuid import UUID

class JobCreate(BaseModel):
    job_type: str = Field(..., min_length=1, max_length=100)
    input_data: dict = Field(default_factory=dict)
    triggered_by: UUID | None = None

class JobUpdate(BaseModel):
    input_data: dict | None = None
    result: dict | None = None
    error: str | None = None
```

### Output Schemas (`output.py`)
```python
from pydantic import BaseModel
from uuid import UUID
from datetime import datetime

class JobResponse(BaseModel):
    id: UUID
    reference_number: str | None
    job_type: str
    state: str
    input_data: dict
    result: dict | None
    error: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
```

---

## Step 3: Service (`service.py`)

```python
from pattern_stack.atoms.patterns.services import BaseService
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from .models import Job
from .schemas.input import JobCreate, JobUpdate

class JobService(BaseService[Job, JobCreate, JobUpdate]):
    model = Job

    # Inherited (do NOT reimplement):
    # create, get, update, delete, list, exists, count, bulk_*

    # Custom methods only:
    async def get_by_type(
        self, db: AsyncSession, job_type: str, limit: int = 10
    ) -> list[Job]:
        result = await db.execute(
            select(Job)
            .where(Job.job_type == job_type)
            .order_by(Job.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_pending(self, db: AsyncSession) -> list[Job]:
        result = await db.execute(
            select(Job).where(Job.state == "pending")
        )
        return list(result.scalars().all())
```

---

## Step 4: Exports (`__init__.py`)

```python
from .models import Job
from .schemas.input import JobCreate, JobUpdate
from .schemas.output import JobResponse
from .service import JobService

__all__ = ["Job", "JobCreate", "JobUpdate", "JobResponse", "JobService"]
```

---

## Key Rules

1. **One model per feature** — if you need to compose models, do it in molecules
2. **Services contain data operations only** — no cross-feature logic, no HTTP concerns
3. **Inherit BaseService** — get CRUD for free, only add custom queries
4. **Schemas are Pydantic BaseModel** — separate input (Create/Update) from output (Response)
5. **Use `model_config = {"from_attributes": True}`** in response schemas for ORM mapping
6. **Import only from atoms** — never import from other features, molecules, or organisms
7. **Use Field()** for model fields — never raw `mapped_column()` or `Column()`
8. **Use proper types** — `UUID` for IDs, `Decimal` for money, `dict` for JSON, `datetime` for timestamps

---

## Testing Features

```python
import pytest
from pattern_stack.testing.factories import AsyncFactory

class JobFactory(AsyncFactory):
    class Meta:
        model = Job
    job_type = "develop.run"
    input_data = {"repo": "https://github.com/test/repo"}

@pytest.mark.unit
async def test_job_creation(db):
    service = JobService()
    job = await service.create(db, JobCreate(
        job_type="develop.run",
        input_data={"repo": "test"},
    ))
    assert job.state == "pending"
    assert job.job_type == "develop.run"

@pytest.mark.unit
async def test_job_transition(db):
    job = await JobFactory.create_async(db)
    job.transition_to("running")
    await db.commit()
    assert job.state == "running"

@pytest.mark.unit
async def test_invalid_transition(db):
    job = await JobFactory.create_async(db)
    with pytest.raises(InvalidStateTransitionError):
        job.transition_to("completed")  # Can't go pending→completed
```
