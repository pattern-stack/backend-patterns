# Organisms - The Interface Layer

Organisms are the thin adapters that connect your application to the outside world. They handle protocol-specific concerns while delegating business logic to molecules.

## What Are Organisms?

Organisms are the "doors and windows" of your application - the entry points where external requests come in. They translate between external protocols (HTTP, CLI, WebSocket) and your internal architecture.

### Types of Organisms

```
organisms/
├── api/
│   ├── v1/
│   │   ├── users.py      # HTTP endpoints for users
│   │   ├── projects.py   # HTTP endpoints for projects
│   │   └── catalog.py    # HTTP endpoints for catalog
│   └── dependencies.py   # FastAPI dependencies
├── cli/
│   ├── __init__.py
│   └── commands/
│       ├── migrate.py    # CLI for database migrations
│       └── sync.py       # CLI for data sync
├── websocket/
│   └── handlers.py       # WebSocket connection handlers
└── graphql/
    └── schema.py        # GraphQL schema and resolvers
```

## Key Characteristics

### 1. Protocol Translation Only

Organisms handle protocol-specific concerns, nothing more:

```python
# organisms/api/v1/users.py
from fastapi import APIRouter, Depends, HTTPException
from app.molecules.apis import UserAPI
from app.features.users.schemas import UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=UserResponse)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new user."""
    try:
        api = UserAPI()
        user = await api.create(db, data, current_user)
        return UserResponse.from_orm(user)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except PermissionError:
        raise HTTPException(403, "Insufficient permissions")
```

### 2. Minimal Logic

The only logic in organisms is for protocol handling:

```python
# ✅ GOOD - Protocol-specific error handling
@router.get("/{id}")
async def get_user(id: UUID, ...):
    try:
        return await api.get(db, id, current_user)
    except NotFoundError:
        raise HTTPException(404, f"User {id} not found")

# ❌ BAD - Business logic in organism
@router.post("/")
async def create_user(data: UserCreate, ...):
    if data.email.endswith("competitor.com"):  # NO! This is business logic
        raise HTTPException(400, "Invalid email domain")
```

### 3. Dependency Injection

Organisms handle framework-specific dependency injection:

```python
# organisms/api/dependencies.py
async def get_db():
    """FastAPI dependency for database sessions."""
    async with async_session() as session:
        yield session

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Extract and validate current user from JWT."""
    # Token validation logic
    return user
```

## HTTP API Example (FastAPI)

### Router Setup
```python
# organisms/api/v1/catalog.py
from fastapi import APIRouter, BackgroundTasks
from app.molecules.catalog_context import CatalogAPI, CatalogWorkflows

router = APIRouter(prefix="/catalog", tags=["catalog"])

@router.get("/metrics", response_model=List[MetricResponse])
async def list_metrics(
    project_id: UUID,
    search: str = None,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """List metrics with optional search."""
    api = CatalogAPI()
    filter = MetricFilter(
        project_id=project_id,
        name_like=search
    )
    return await api.list_metrics(db, filter, user)

@router.post("/refresh", response_model=WorkflowResponse)
async def trigger_refresh(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    """Trigger full catalog refresh in background."""
    # Delegate to workflow facade
    background_tasks.add_task(
        CatalogWorkflows.refresh_full_catalog,
        db, user.organization_id, user
    )
    
    return WorkflowResponse(
        status="started",
        message="Catalog refresh initiated"
    )
```

### Error Handling
```python
# organisms/api/v1/base.py
from fastapi import HTTPException

def handle_api_errors(func):
    """Decorator to convert internal errors to HTTP errors."""
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except NotFoundError as e:
            raise HTTPException(404, str(e))
        except ValueError as e:
            raise HTTPException(400, str(e))
        except PermissionError as e:
            raise HTTPException(403, "Insufficient permissions")
        except Exception as e:
            # Log unexpected errors
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(500, "Internal server error")
    return wrapper
```

## CLI Example

```python
# organisms/cli/commands/sync.py
import click
from app.molecules.catalog_context import CatalogWorkflows

@click.command()
@click.option("--org-id", required=True, help="Organization ID")
@click.option("--full", is_flag=True, help="Full refresh")
async def sync_catalog(org_id: str, full: bool):
    """Sync catalog data from external sources."""
    async with get_db_session() as db:
        # Get system user for CLI operations
        system_user = await get_system_user(db, org_id)
        
        if full:
            click.echo("Starting full catalog refresh...")
            result = await CatalogWorkflows.refresh_full_catalog(
                db, UUID(org_id), system_user
            )
            click.echo(f"Completed: {result['statistics']}")
        else:
            click.echo("Starting incremental sync...")
            # Different workflow for incremental
```

## WebSocket Example

```python
# organisms/websocket/handlers.py
from fastapi import WebSocket, WebSocketDisconnect
from app.molecules.apis import NotificationAPI

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[UUID, WebSocket] = {}
    
    async def connect(self, websocket: WebSocket, user_id: UUID):
        await websocket.accept()
        self.active_connections[user_id] = websocket
    
    async def broadcast_to_user(self, user_id: UUID, message: dict):
        if user_id in self.active_connections:
            websocket = self.active_connections[user_id]
            await websocket.send_json(message)

manager = ConnectionManager()

@app.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    # Validate token and get user
    user = await validate_websocket_token(token)
    
    await manager.connect(websocket, user.id)
    
    try:
        while True:
            # Receive messages
            data = await websocket.receive_json()
            
            # Delegate to molecules
            api = NotificationAPI()
            await api.mark_as_read(db, data["notification_id"], user)
            
    except WebSocketDisconnect:
        manager.disconnect(user.id)
```

## GraphQL Example

```python
# organisms/graphql/schema.py
from strawberry import type, field
from app.molecules.apis import UserAPI, ProjectAPI

@type
class User:
    id: UUID
    email: str
    name: str
    
    @field
    async def projects(self, info) -> List["Project"]:
        """Resolve user's projects."""
        api = ProjectAPI()
        db = info.context["db"]
        current_user = info.context["user"]
        
        return await api.list_by_user(db, self.id, current_user)

@type
class Query:
    @field
    async def me(self, info) -> User:
        """Get current user."""
        return info.context["user"]
    
    @field
    async def users(self, info) -> List[User]:
        """List all users."""
        api = UserAPI()
        db = info.context["db"]
        current_user = info.context["user"]
        
        return await api.list(db, UserFilter(), current_user)
```

## Best Practices

### 1. Keep It Thin
```python
# ✅ GOOD - Thin endpoint
@router.post("/projects")
async def create_project(data: ProjectCreate, ...):
    api = ProjectAPI()
    return await api.create(db, data, user)

# ❌ BAD - Too much logic
@router.post("/projects")
async def create_project(data: ProjectCreate, ...):
    # Don't put orchestration here!
    project = await create_project_logic(...)
    await send_notifications(...)
    await update_quotas(...)
```

### 2. Consistent Error Handling
```python
# Create a standard error handler
async def standard_endpoint(api_method, *args, **kwargs):
    try:
        return await api_method(*args, **kwargs)
    except NotFoundError:
        raise HTTPException(404)
    except PermissionError:
        raise HTTPException(403)
```

### 3. Use Framework Features
```python
# FastAPI dependencies for common needs
CurrentUser = Annotated[User, Depends(get_current_user)]
DatabaseSession = Annotated[AsyncSession, Depends(get_db)]

@router.get("/users")
async def list_users(
    db: DatabaseSession,
    user: CurrentUser,
    page: int = Query(1, ge=1),
    size: int = Query(20, le=100)
):
    # Clean parameter handling
```

### 4. Document Well
```python
@router.post(
    "/metrics",
    response_model=MetricResponse,
    summary="Create a new metric",
    responses={
        400: {"description": "Invalid metric definition"},
        403: {"description": "Insufficient permissions"},
        409: {"description": "Metric already exists"}
    }
)
async def create_metric(...):
    """
    Create a new metric in the catalog.
    
    Requires write:catalog permission.
    Validates metric calculation syntax.
    """
```

## What Doesn't Belong?

### ❌ Business Logic
Any domain rules or calculations belong in features.

### ❌ Data Access
Direct database queries belong in features.

### ❌ Permission Checks
These belong in molecules (though organisms handle auth extraction).

### ❌ Complex Orchestration
Multi-step workflows belong in molecules.

## Testing Organisms

Test protocol handling and error conversion:

```python
# tests/organisms/api/test_users.py
async def test_create_user_endpoint():
    async with AsyncClient(app=app) as client:
        response = await client.post(
            "/api/v1/users",
            json={"email": "test@example.com", "name": "Test"},
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 201
        assert response.json()["email"] == "test@example.com"

async def test_permission_error_returns_403():
    # Mock insufficient permissions
    async with AsyncClient(app=app) as client:
        response = await client.post(
            "/api/v1/users",
            json={...},
            headers={"Authorization": f"Bearer {limited_token}"}
        )
        
        assert response.status_code == 403
```

## Summary

Organisms are your interface adapters. They:
- **Handle protocols** - HTTP, CLI, WebSocket, GraphQL
- **Translate errors** - Internal exceptions to protocol errors
- **Extract context** - User, database session, etc.
- **Stay thin** - Minimal logic, maximum delegation

Next: [The Molecular Contexts Story →](./05-MOLECULAR_CONTEXTS_STORY.md)