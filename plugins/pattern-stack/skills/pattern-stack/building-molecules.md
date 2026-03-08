# Building Molecules

Molecules compose multiple feature services into domain entities, workflows, and API facades. They contain **business logic** that spans features. Molecules can import from **Features** and **Atoms**.

## Molecule Structure
```
molecules/
├── __init__.py
├── exceptions.py              # Shared molecule exceptions
├── entities/
│   ├── __init__.py
│   └── household_entity.py    # Domain aggregate
├── workflows/
│   ├── __init__.py
│   └── develop.py             # Multi-step orchestration
└── apis/
    ├── __init__.py
    └── transaction_api.py     # Permission facade
```

---

## Entities — Domain Aggregates

Entities compose multiple services and add business logic. They are the primary molecule pattern.

```python
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from features.jobs import JobService, JobCreate
from features.agent_runs import AgentRunService, AgentRunCreate

class JobEntity:
    """Domain aggregate for job + agent run lifecycle."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.job_service = JobService()
        self.agent_run_service = AgentRunService()

    async def create_job(self, job_type: str, input_data: dict) -> Job:
        """Create a job and prepare it for execution."""
        job = await self.job_service.create(self.db, JobCreate(
            job_type=job_type,
            input_data=input_data,
        ))
        return job

    async def start_phase(self, job_id: UUID, phase: str, model: str) -> AgentRun:
        """Record start of a new phase execution."""
        return await self.agent_run_service.create(self.db, AgentRunCreate(
            job_id=job_id,
            phase=phase,
            model_used=model,
        ))

    async def complete_phase(self, run_id: UUID, artifact: dict, tokens: int, duration_ms: int):
        """Record successful phase completion."""
        await self.agent_run_service.update(self.db, run_id, AgentRunUpdate(
            artifact=artifact,
            tokens_used=tokens,
            duration_ms=duration_ms,
        ))

    async def get_job_with_runs(self, job_id: UUID) -> dict:
        """Get job with all its phase runs — cross-feature composition."""
        job = await self.job_service.get(self.db, job_id)
        if not job:
            raise JobNotFoundError(job_id)
        runs = await self.agent_run_service.get_by_job(self.db, job_id)
        return {"job": job, "runs": runs}
```

### Entity Rules
- Accept `db: AsyncSession` in constructor
- Compose services via instantiation (not inheritance)
- **No permission checks** — that's for organisms
- **No HTTP serialization** — return domain objects
- Factory methods for complex creation flows
- Lazy-load services only when needed

---

## Workflows — Multi-Step Orchestration

Workflows coordinate multi-entity operations with defined phases.

```python
from dataclasses import dataclass
from typing import Protocol

class GateHandler(Protocol):
    async def present_gate(
        self, phase: str, artifact: str, job: Job,
    ) -> tuple[GateDecision, str | None]: ...

class AutoApproveGateHandler:
    async def present_gate(self, phase, artifact, job):
        return GateDecision.APPROVE, None

@dataclass
class DevelopWorkflow:
    """Multi-phase SDLC orchestration."""
    db: AsyncSession
    runner_pool: RunnerPool
    gate_handler: GateHandler | None = None

    PHASES = ["understand", "plan", "spec", "implement", "validate"]

    async def run(self, job: Job) -> Job:
        job.transition_to("running")
        await self.db.flush()

        for phase in self.PHASES:
            runner = self.runner_pool.get_runner(phase)
            result = await runner.run(phase, job.input_data)

            if self.gate_handler:
                decision, feedback = await self.gate_handler.present_gate(
                    phase, result, job
                )
                if decision == GateDecision.REJECT:
                    job.transition_to("failed")
                    job.error = f"Rejected at {phase}: {feedback}"
                    await self.db.flush()
                    return job

        job.transition_to("completed")
        job.result = {"phases_completed": self.PHASES}
        await self.db.flush()
        return job
```

### Workflow Rules
- Use `@dataclass` for clean dependency injection
- Define phases/steps explicitly
- Gate handlers are optional (Protocol-based)
- Workflows return domain objects, not HTTP responses
- Handle failure states within the workflow
- Use `db.flush()` for intermediate persistence (commit at organism level)

---

## API Facades — Permission Filtering

API facades filter responses based on viewer permissions. Used when different users see different fields.

```python
from pattern_stack.molecules.apis import SchemaBasedAPIBase

class TransactionAPI(
    SchemaBasedAPIBase[
        Transaction,
        TransactionPublic,    # Anyone can see
        TransactionOwner,     # Owner sees more
        TransactionAdmin,     # Admin sees everything
    ]
):
    public_schema = TransactionPublic
    owner_schema = TransactionOwner
    admin_schema = TransactionAdmin

    def _is_owner(self, viewer, resource) -> bool:
        return resource.account.user_id == viewer.id

    def _is_admin(self, viewer) -> bool:
        return viewer.is_superuser
```

### Facade Rules
- Always return Pydantic response schemas
- Permission checks here, business logic in entities
- Service account bypasses permissions
- Raise `PermissionDeniedError` or `ValueError`

---

## Exceptions

```python
# molecules/exceptions.py
class MoleculeError(Exception):
    """Base for all molecule errors."""

class JobNotFoundError(MoleculeError):
    def __init__(self, job_id):
        super().__init__(f"Job {job_id} not found")
        self.job_id = job_id

class WorkflowError(MoleculeError):
    """Raised when a workflow step fails."""

class OrchestratorError(MoleculeError):
    """Raised when orchestration logic fails."""
```

---

## Decision Guide

| Situation | Use |
|-----------|-----|
| Simple CRUD for one model | Feature service (not a molecule) |
| Compose 2+ services with business logic | Entity |
| Multi-step process with phases | Workflow |
| Different users see different fields | API facade |
| Cross-feature validation | Entity method |
| Error that spans features | Molecule exception |

---

## Testing Molecules

```python
from unittest.mock import AsyncMock

@pytest.mark.unit
async def test_job_entity_creates_with_runs(db):
    entity = JobEntity(db)
    job = await entity.create_job("develop.run", {"repo": "test"})
    run = await entity.start_phase(job.id, "understand", "claude-opus")
    assert run.job_id == job.id
    assert run.phase == "understand"

@pytest.mark.unit
async def test_workflow_completes_all_phases(db):
    mock_runner_pool = AsyncMock(spec=RunnerPool)
    mock_runner_pool.get_runner.return_value.run = AsyncMock(return_value="result")

    workflow = DevelopWorkflow(db, mock_runner_pool, AutoApproveGateHandler())
    job = await JobFactory.create_async(db)
    result = await workflow.run(job)
    assert result.state == "completed"
    assert mock_runner_pool.get_runner.call_count == 5  # 5 phases
```
