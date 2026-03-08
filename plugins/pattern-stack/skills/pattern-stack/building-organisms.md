# Building Organisms

Organisms expose functionality through interfaces: REST APIs, CLI commands, MCP servers. They are **thin** — no business logic. They delegate to molecules and features. Organisms can import from **all lower layers**.

## Organism Structure
```
organisms/
├── __init__.py                # Facade exports
├── dispatcher.py              # Facade: webhook dispatch
├── task.py                    # Facade: job status/cancel
├── api/
│   ├── __init__.py
│   ├── app.py                 # App factory, router inclusion
│   └── routers/
│       ├── __init__.py
│       ├── jobs.py
│       ├── webhooks.py
│       └── health.py
└── cli/
    ├── __init__.py
    └── commands.py            # Typer/Click CLI
```

---

## Facades — Thin Orchestration Layer

Facades coordinate molecule entities and feature services for a specific use case. No business logic — just delegation.

```python
from dataclasses import dataclass
from sqlalchemy.ext.asyncio import AsyncSession

from molecules.entities.job_entity import JobEntity
from molecules.workflows.develop import DevelopWorkflow
from features.jobs import JobResponse

@dataclass
class Dispatcher:
    db: AsyncSession

    async def dispatch_from_webhook(self, event_type: str, payload: dict) -> JobResponse:
        """Parse webhook, create job, enqueue for processing."""
        entity = JobEntity(self.db)
        job = await entity.create_job(
            job_type=f"webhook.{event_type}",
            input_data=payload,
        )
        # Enqueue via jobs subsystem
        queue = get_job_queue()
        await queue.enqueue("develop.run", {"job_id": str(job.id)})
        await self.db.commit()
        return JobResponse.model_validate(job)

    async def dispatch_manual(self, job_type: str, input_data: dict) -> JobResponse:
        """Create job from manual input."""
        entity = JobEntity(self.db)
        job = await entity.create_job(job_type=job_type, input_data=input_data)
        queue = get_job_queue()
        await queue.enqueue("develop.run", {"job_id": str(job.id)})
        await self.db.commit()
        return JobResponse.model_validate(job)
```

### Facade Rules
- Use `@dataclass` for clean DI
- Accept `db: AsyncSession` (from router dependency)
- Delegate to entities/services — don't contain logic
- Return Pydantic response schemas (not ORM objects)
- Call `db.commit()` here (not in molecules)
- Handle exceptions from molecules and convert to API exceptions

---

## REST Routers

```python
from fastapi import APIRouter, Depends, Query, HTTPException
from pattern_stack.atoms.api import NotFoundException, PaginationParams

from features.jobs import JobService, JobResponse, JobCreate
from organisms.dispatcher import Dispatcher

router = APIRouter(prefix="/jobs", tags=["jobs"])
service = JobService()

# Dependency for database session
async def get_db():
    async with get_async_session() as session:
        yield session

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]


@router.post("/", response_model=JobResponse, status_code=201)
async def create_job(data: JobCreate, db: DatabaseSession):
    job = await service.create(db, data)
    await db.commit()
    return job


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: UUID, db: DatabaseSession):
    job = await service.get(db, job_id)
    if not job:
        raise NotFoundException(message="Job not found")
    return job


@router.get("/", response_model=list[JobResponse])
async def list_jobs(
    db: DatabaseSession,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    items, total = await service.list(db, offset=offset, limit=limit)
    return items


@router.post("/{job_id}/cancel", response_model=JobResponse)
async def cancel_job(job_id: UUID, db: DatabaseSession):
    job = await service.get(db, job_id)
    if not job:
        raise NotFoundException(message="Job not found")
    try:
        job.transition_to("cancelled")
        await db.commit()
    except InvalidStateTransitionError as e:
        raise HTTPException(status_code=409, detail=str(e))
    return job
```

### Webhook Router
```python
webhook_router = APIRouter(prefix="/webhooks", tags=["webhooks"])

@webhook_router.post("/github")
async def github_webhook(
    request: Request,
    db: DatabaseSession,
):
    # Validate signature
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256")
    if not verify_github_signature(body, signature, webhook_secret):
        raise HTTPException(status_code=401, detail="Invalid signature")

    payload = await request.json()
    event_type = request.headers.get("X-GitHub-Event")

    dispatcher = Dispatcher(db)
    result = await dispatcher.dispatch_from_webhook(event_type, payload)
    return result
```

### Error Translation Pattern
```python
# Map molecule exceptions to HTTP status codes
EXCEPTION_MAP = {
    JobNotFoundError: (404, "Job not found"),
    WorkflowError: (500, "Workflow failed"),
    InvalidStateTransitionError: (409, "Invalid state transition"),
    PermissionDeniedError: (403, "Permission denied"),
}
```

---

## App Factory & Router Registration

```python
# organisms/api/app.py
from pattern_stack.atoms.app import create_app
from config.settings import get_settings

app = create_app(get_settings())

# Register routers
from organisms.api.routers import jobs, webhooks
app.include_router(jobs.router, prefix="/api/v1")
app.include_router(webhooks.webhook_router, prefix="/api/v1")
```

Built-in endpoints from `create_app()`:
- `GET /health` — `{status, version, environment}`
- `GET /ready` — comprehensive readiness check (DB, cache, events)

---

## Dependency Injection

```python
from fastapi import Depends
from typing import Annotated

# Database session
async def get_db():
    async with get_async_session() as session:
        yield session

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]

# Auth (if needed)
async def get_current_user(token: str = Depends(oauth2_scheme)):
    payload = decode_token(token)
    return await user_service.get(db, payload["sub"])

CurrentUser = Annotated[User, Depends(get_current_user)]

# Facade factory
def get_dispatcher(db: DatabaseSession) -> Dispatcher:
    return Dispatcher(db)
```

---

## CLI Commands

```python
import typer
from asyncio import run as arun

app = typer.Typer(name="pts")

@app.command()
def dispatch(
    job_type: str = typer.Argument(..., help="Job type to dispatch"),
    input_json: str = typer.Option("{}", "--input", "-i", help="JSON input"),
):
    """Dispatch a new job."""
    async def _run():
        async with get_async_session() as db:
            dispatcher = Dispatcher(db)
            result = await dispatcher.dispatch_manual(job_type, json.loads(input_json))
            typer.echo(f"Job created: {result.id}")
    arun(_run())

@app.command()
def status(job_id: str = typer.Argument(..., help="Job ID")):
    """Check job status."""
    async def _run():
        async with get_async_session() as db:
            service = JobService()
            job = await service.get(db, UUID(job_id))
            if not job:
                typer.echo("Job not found", err=True)
                raise typer.Exit(1)
            typer.echo(f"State: {job.state}")
    arun(_run())
```

---

## Scope Registry (Multi-Tenant)

```python
from pattern_stack.atoms.patterns import ScopeRegistry, initialize_session, get_scope

@ScopeRegistry.register("household_ids")
async def load_households(db, user_id):
    return await household_service.get_user_household_ids(db, user_id)

# In middleware or dependency
async def scope_middleware(request, call_next, db, user):
    await initialize_session(db, user.id)
    response = await call_next(request)
    cleanup_session()
    return response
```

---

## Key Rules
1. **No business logic** in routers — delegate to facades/entities/services
2. **Commit in organisms** — molecules use `flush()`, organisms `commit()`
3. **Return Pydantic schemas** — never return raw ORM objects from API
4. **Translate exceptions** — molecule errors → HTTP status codes
5. **Use DI** — FastAPI `Depends()` for db, auth, facades
