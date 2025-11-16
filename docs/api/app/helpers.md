# FastAPI Integration

Complete API reference for integrating Pattern Stack with FastAPI applications.

## Table of Contents

- [Application Factory](#application-factory)
- [Lifecycle Management](#lifecycle-management)
- [Auto-Configuration](#auto-configuration)
- [Health Endpoints](#health-endpoints)
- [Event System Integration](#event-system-integration)
- [Middleware](#middleware)
- [Exception Handling](#exception-handling)

## Application Factory

### `create_app(settings: Settings | None = None) -> FastAPI`

Create a fully configured FastAPI application with Pattern Stack integration.

**Location**: `pattern_stack.atoms.app.create_app`

**Parameters**:
- `settings` (`Settings | None`): Optional settings instance. If not provided, uses `get_settings()` defaults.

**Returns**:
- `FastAPI`: Configured FastAPI application with:
  - CORS middleware
  - Request logging with request ID tracking
  - Exception handlers for API errors
  - Health and readiness endpoints
  - Lifecycle management
  - Settings injection

**Example**:

```python
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import get_settings

# Basic usage - uses default settings
app = create_app()

# With custom settings
settings = get_settings()
app = create_app(settings)

# Settings are stored in app.state
print(app.state.settings.APP_NAME)
```

**What It Configures**:

1. **Application Metadata**:
   - Title: `settings.APP_NAME`
   - Version: `settings.APP_VERSION`
   - Debug mode: `settings.DEBUG`
   - Docs: `/docs` (Swagger UI)
   - ReDoc: `/redoc`

2. **Middleware** (in order):
   - CORS (Cross-Origin Resource Sharing)
   - Request logging with UUID tracking

3. **Exception Handlers**:
   - `APIException` → JSON error response
   - `RequestValidationError` → 422 with error details
   - `ValidationError` → 422 with Pydantic errors
   - `RuntimeError` → 500 with debug info
   - `Exception` → 500 generic error

4. **Built-in Endpoints**:
   - `GET /health` → Service health status
   - `GET /ready` → Readiness check with dependencies

5. **Lifecycle**:
   - Startup: Module verification, logging
   - Shutdown: Cleanup tasks

**Settings Reference**:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Pattern Stack App"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # CORS
    CORS_ALLOW_ORIGINS: str = "*"
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list[str] = ["*"]
    CORS_ALLOW_HEADERS: list[str] = ["*"]

    # Database
    DATABASE_URL: str

    # Events (auto-configured)
    EVENT_BACKEND: str = "database"
    EVENT_PUBLISH_TO_BUS: bool = True

    def get_cors_allow_origins(self) -> list[str]:
        """Parse CORS origins from string or list."""
        if isinstance(self.CORS_ALLOW_ORIGINS, str):
            return [origin.strip() for origin in self.CORS_ALLOW_ORIGINS.split(",")]
        return self.CORS_ALLOW_ORIGINS
```

---

## Lifecycle Management

### `lifespan(app: FastAPI) -> AsyncGenerator[None, None]`

Application lifecycle context manager for startup and shutdown events.

**Location**: `pattern_stack.atoms.app.lifespan`

**Purpose**:
- Replaces deprecated `@app.on_event` decorators
- Manages application initialization and cleanup
- Verifies Pattern Stack modules at startup
- Provides structured logging for lifecycle events

**Automatic Behavior**:

**Startup**:
1. Logs application startup with name and version
2. Verifies all Pattern Stack core modules
3. Caches module availability in `app.state.modules_available`
4. Logs completion

**Shutdown**:
1. Logs shutdown initiation
2. Performs cleanup (extensible for custom cleanup)
3. Logs completion

**Verified Modules**:
- `pattern_stack.atoms`
- `pattern_stack.atoms.api`
- `pattern_stack.atoms.config`
- `pattern_stack.atoms.data`
- `pattern_stack.atoms.security`
- `pattern_stack.atoms.validators`

**Usage** (automatic):

```python
# Lifespan is automatically used by create_app()
app = create_app(settings)

# Already configured - no action needed
```

**Custom Lifecycle Extension**:

```python
from pattern_stack.atoms.app import create_app
from contextlib import asynccontextmanager

@asynccontextmanager
async def custom_lifespan(app: FastAPI):
    """Extend with custom startup/shutdown logic."""
    # Call original lifespan
    from pattern_stack.atoms.app.lifecycle import lifespan as base_lifespan

    async with base_lifespan(app):
        # Additional startup
        await initialize_custom_services()

        yield

        # Additional shutdown
        await cleanup_custom_services()

# Use custom lifespan
app = FastAPI(lifespan=custom_lifespan)
```

---

## Auto-Configuration

The event system auto-configures when the FastAPI app starts.

### How It Works

1. **Settings Loaded**: `create_app()` loads or accepts settings
2. **Settings Stored**: Settings stored in `app.state.settings`
3. **Lazy Initialization**: Event system initializes on first use
4. **Backend Selection**: Reads `EVENT_BACKEND` from settings
5. **Singleton Pattern**: Same instance reused throughout app lifetime

### Configuration Flow

```
FastAPI App Created
    ↓
Settings Loaded/Injected
    ↓
App State Initialized (app.state.settings = settings)
    ↓
First Event System Access (get_event_store())
    ↓
Factory Reads Settings (settings.EVENT_BACKEND)
    ↓
Backend Created (DatabaseEventStore or MemoryEventStore)
    ↓
Singleton Cached (reused for subsequent calls)
```

### Accessing Configured Systems

```python
from pattern_stack.atoms.shared.events import (
    get_event_store,
    get_event_system,
    get_event_bus
)

# In route handlers
@app.post("/orders")
async def create_order():
    # Auto-configured event system
    event_system = get_event_system()

    # Auto-configured event store
    store = get_event_store()

    # Auto-configured event bus
    bus = get_event_bus()

    # All singletons - same instance throughout app
```

### Override Auto-Configuration

```python
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.shared.events import EventStoreConfig

app = create_app()

@app.on_event("startup")
async def override_event_config():
    """Force specific event configuration."""
    # Override auto-configuration
    EventStoreConfig.configure_for_testing()  # Use memory backend

    # Or
    EventStoreConfig.configure_for_production(
        database_url="postgresql+asyncpg://...",
        publish_to_bus=True
    )
```

---

## Health Endpoints

### `GET /health`

Basic health check endpoint.

**Response** (200 OK):

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production"
}
```

**Use Cases**:
- Load balancer health checks
- Monitoring/uptime checks
- Quick service verification

**Always Returns**: 200 OK (unless app is completely down)

---

### `GET /ready`

Comprehensive readiness check for service dependencies.

**Checks**:
1. **Database**: PostgreSQL connectivity (5s timeout)
2. **Dependencies**: Pattern Stack modules availability
3. **Cache**: Redis/Memory cache (optional)

**Response** (200 OK - Ready):

```json
{
  "status": "ready",
  "checks": {
    "database": true,
    "dependencies": true,
    "cache": true
  }
}
```

**Response** (503 Service Unavailable - Not Ready):

```json
{
  "status": "not_ready",
  "checks": {
    "database": false,
    "dependencies": true,
    "cache": null
  }
}
```

**Check Details**:

| Check | Required | Null Meaning | Failure Impact |
|-------|----------|--------------|----------------|
| `database` | Yes | Never null | 503 returned |
| `dependencies` | Yes | Never null | 503 returned |
| `cache` | No | Not configured | Ignored |

**Use Cases**:
- Kubernetes readiness probes
- Deployment health checks
- Pre-traffic validation
- Dependency verification

**Implementation**:

```python
# Readiness check logic
@app.get("/ready")
async def ready():
    checks = {}

    # Database check with timeout
    try:
        async with engine.connect() as conn:
            result = await asyncio.wait_for(
                conn.scalar(text("SELECT 1")),
                timeout=5.0
            )
            checks["database"] = result == 1
    except Exception:
        checks["database"] = False

    # Dependencies check (cached at startup)
    checks["dependencies"] = app.state.modules_available

    # Cache check (optional)
    try:
        cache = get_cache()
        await cache.set("health_check", "ok", ttl=1)
        checks["cache"] = await cache.get("health_check") == "ok"
    except ImportError:
        checks["cache"] = None  # Not configured
    except Exception:
        checks["cache"] = False

    # 503 if any required check fails
    required = {k: v for k, v in checks.items() if v is not None}
    if not all(required.values()):
        return JSONResponse(status_code=503, content={
            "status": "not_ready",
            "checks": checks
        })

    return {"status": "ready", "checks": checks}
```

---

## Event System Integration

### Accessing the Event System

```python
from pattern_stack.atoms.shared.events import get_event_system, EventData, EventCategory
from fastapi import APIRouter
from uuid import uuid4

router = APIRouter()

@router.post("/orders")
async def create_order(order_data: OrderCreate):
    # Create order in database
    order = await order_service.create(order_data)

    # Emit event
    event_system = get_event_system()
    await event_system.notify(EventData(
        event_category=EventCategory.BUSINESS,
        event_type="order.created",
        entity_type="order",
        entity_id=order.id,
        metadata={
            "customer_id": str(order.customer_id),
            "total": float(order.total)
        }
    ))

    return order
```

### Background Event Emission

```python
from fastapi import BackgroundTasks

@router.post("/orders")
async def create_order(
    order_data: OrderCreate,
    background_tasks: BackgroundTasks
):
    order = await order_service.create(order_data)

    # Emit in background to avoid blocking response
    async def emit_event():
        event_system = get_event_system()
        await event_system.notify(EventData(
            event_category=EventCategory.BUSINESS,
            event_type="order.created",
            entity_type="order",
            entity_id=order.id
        ))

    background_tasks.add_task(emit_event)
    return order
```

### Dependency Injection Pattern

```python
from fastapi import Depends
from pattern_stack.atoms.shared.events import EventSystem, get_event_system

async def get_events() -> EventSystem:
    """Dependency for event system."""
    return get_event_system()

@router.post("/orders")
async def create_order(
    order_data: OrderCreate,
    events: EventSystem = Depends(get_events)
):
    order = await order_service.create(order_data)
    await events.notify(...)
    return order
```

---

## Middleware

### LoggingMiddleware

Automatically added by `create_app()`. Provides:
- Request ID generation (UUID per request)
- Request/response logging
- Performance tracking
- Error context

**Access Request ID**:

```python
from fastapi import Request

@app.get("/example")
async def example(request: Request):
    request_id = getattr(request.state, "request_id", None)
    logger.info(f"Processing request {request_id}")
```

### CORSMiddleware

Automatically configured from settings:

```python
# Configured via settings
CORS_ALLOW_ORIGINS = "https://example.com,https://app.example.com"
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_METHODS = ["GET", "POST", "PUT", "DELETE"]
CORS_ALLOW_HEADERS = ["*"]
```

**Dynamic CORS**:

```python
settings.get_cors_allow_origins()  # Parses comma-separated string
```

---

## Exception Handling

### Automatic Exception Handlers

All exceptions are converted to consistent JSON responses:

```json
{
  "error": {
    "message": "Error description",
    "code": "ERROR_CODE",
    "status_code": 400
  }
}
```

### Exception Types

**APIException** (Custom application errors):

```python
from pattern_stack.atoms.api.exceptions import APIException

@app.get("/users/{user_id}")
async def get_user(user_id: str):
    user = await user_service.get(user_id)
    if not user:
        raise APIException(
            message="User not found",
            code="USER_NOT_FOUND",
            status_code=404
        )
    return user

# Response: 404 with formatted error
```

**ValidationError** (Pydantic validation):

```python
# Automatic validation
class OrderCreate(BaseModel):
    total: float
    customer_id: UUID

@app.post("/orders")
async def create_order(order: OrderCreate):
    # Invalid data triggers ValidationError
    # Automatically formatted to 422 response
    ...
```

**RuntimeError** (Application errors):

```python
# Caught and formatted automatically
raise RuntimeError("Database connection failed")

# Response: 500 with error (details in debug mode only)
```

### Debug Mode

Enable detailed error responses:

```python
# settings.py
DEBUG = True  # Include stack traces in 500 errors

# Production
DEBUG = False  # Generic error messages only
```

---

## Complete Integration Example

```python
# app/main.py
from pattern_stack.atoms.app import create_app
from pattern_stack.atoms.config.settings import get_settings
from pattern_stack.atoms.shared.events import EventStoreConfig
from .routers import users, orders

# Create app
app = create_app(get_settings())

# Optional: Override event configuration
@app.on_event("startup")
async def configure():
    if app.state.settings.ENVIRONMENT == "test":
        EventStoreConfig.configure_for_testing()

# Add your routers
app.include_router(users.router, prefix="/api/users", tags=["users"])
app.include_router(orders.router, prefix="/api/orders", tags=["orders"])

# Custom endpoints
@app.get("/")
async def root():
    return {
        "name": app.state.settings.APP_NAME,
        "version": app.state.settings.APP_VERSION
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

---

## See Also

- [Event System Quick Start](../../events/quickstart.md)
- [Event Configuration](../../events/configuration.md)
- [Event Troubleshooting](../../events/troubleshooting.md)
- [Architecture Overview](../../architecture/event-system.md)
