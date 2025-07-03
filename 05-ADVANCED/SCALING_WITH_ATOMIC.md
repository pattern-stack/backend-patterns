# Scaling with Atomic Architecture

This guide shows how Atomic Architecture naturally scales from monolith to microservices without painful rewrites.

## The Natural Evolution Path

### Stage 1: Simple Monolith (Months 1-6)
```
my-app/
├── atoms/       # Shared foundation
├── features/    # Business domains
├── molecules/   # Simple API facades
└── organisms/   # HTTP endpoints
```

**Characteristics:**
- 1-5 developers
- All code in one repository
- Single deployment unit
- Simple to understand and debug

### Stage 2: Molecular Contexts Emerge (Months 6-12)

As complexity grows, molecules naturally cluster:

```
molecules/
├── apis/                    # Simple CRUD facades
│   ├── user_api.py
│   └── organization_api.py
├── catalog_context/         # Related operations group
│   ├── api_facade.py
│   ├── workflow_facade.py
│   └── workflows/
└── billing_context/         # Another natural grouping
    ├── api_facade.py
    └── workflows/
```

**Characteristics:**
- 5-15 developers
- Teams form around contexts
- Still one deployment
- Clear ownership boundaries

### Stage 3: First Extraction (Year 1+)

When a context needs independent scaling:

```
# Main App
my-app/
├── atoms/              # Still shared
├── features/          # Minus extracted features
├── molecules/         # Minus extracted context
└── organisms/

# Extracted Service
catalog-service/
├── atoms/              # Shared via package
├── features/
│   ├── metrics/
│   ├── tables/
│   └── lineage/
├── molecules/
│   └── catalog_context/
└── organisms/
    └── api/
```

### Stage 4: Service Network (Year 2+)

Multiple services sharing patterns:

```
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   Core API      │  │ Catalog Service │  │ Billing Service │
│                 │  │                 │  │                 │
│  Uses Shared    │  │  Uses Shared    │  │  Uses Shared    │
│  Atoms Package  │  │  Atoms Package  │  │  Atoms Package  │
└─────────────────┘  └─────────────────┘  └─────────────────┘
         │                    │                    │
         └────────────────────┴────────────────────┘
                              │
                    ┌─────────────────┐
                    │  Shared Atoms    │
                    │  NPM Package     │
                    └─────────────────┘
```

## Identifying Extraction Candidates

### Signs a Context is Ready for Extraction

1. **Different Scaling Needs**
   ```
   Catalog Context: Needs GPU for ML processing
   Main App: Standard compute is fine
   → Extract catalog as separate service
   ```

2. **Different Deploy Cycles**
   ```
   Billing Context: Monthly updates (compliance)
   Main App: Daily deployments
   → Extract billing for stability
   ```

3. **Team Boundaries**
   ```
   Analytics Team: Owns reporting context
   Core Team: Owns user/org features
   → Extract for team autonomy
   ```

4. **Performance Isolation**
   ```
   Sync Context: Heavy batch processing
   Main App: Real-time responsiveness
   → Extract to isolate load
   ```

### Extraction Readiness Checklist

Before extracting a molecular context:

- [ ] Context has clear API boundaries (facades)
- [ ] Minimal coupling to other features
- [ ] Team ownership is established
- [ ] Event interface is documented
- [ ] Performance requirements differ
- [ ] Deploy cycle differs from main app

## The Extraction Process

### Step 1: Identify Dependencies

Map out what the context uses:

```python
# Analyze imports in catalog_context
Features used:
- metrics (owned by context)
- tables (owned by context)  
- lineage (owned by context)
- projects (external - needs API)

Atoms used:
- database
- events
- auth
- integrations/dbt_client
```

### Step 2: Create Service Structure

```bash
# New service repository
catalog-service/
├── Dockerfile
├── requirements.txt
├── alembic/           # Separate migrations
├── atoms/             # Copied or imported
├── features/          # Move from main app
│   ├── metrics/
│   ├── tables/
│   └── lineage/
├── molecules/
│   └── catalog_context/  # Move from main app
└── organisms/
    └── api/          # New API layer
```

### Step 3: Replace with API Calls

In the main app, replace direct usage with API calls:

```python
# Before: Direct usage in main app
from app.molecules.catalog_context import CatalogAPI

api = CatalogAPI()
metrics = await api.list_metrics(db, filter, user)

# After: API client in main app
from app.atoms.integrations import CatalogServiceClient

client = CatalogServiceClient()
metrics = await client.list_metrics(project_id, filter)
```

### Step 4: Handle Events

Events now cross service boundaries:

```python
# Catalog service publishes
await publish_event(Event(
    type="catalog.metric.created",
    source="catalog-service",
    data={...}
))

# Main app subscribes
@event_handler("catalog.metric.created")
async def handle_metric_created(event: Event):
    # Update local cache or trigger workflows
```

## Shared Atoms Strategy

### Option 1: Internal Package

```python
# setup.py for shared-atoms package
setup(
    name="mycompany-atoms",
    version="1.0.0",
    packages=["atoms"],
    install_requires=[
        "sqlalchemy>=2.0",
        "pydantic>=2.0",
        "redis>=4.0"
    ]
)

# In each service
pip install git+https://github.com/internal/shared-atoms.git
```

### Option 2: Git Submodule

```bash
# In each service
git submodule add https://github.com/internal/atoms.git atoms
git submodule update --init
```

### Option 3: Copy and Sync

For simpler setups, just copy atoms and keep in sync:

```bash
# Sync script
rsync -av ../main-app/atoms/ ./atoms/ --exclude __pycache__
```

## Communication Patterns

### Synchronous: REST APIs

```python
# Catalog service exposes
@router.get("/api/v1/metrics")
async def list_metrics(project_id: UUID):
    # ... implementation ...

# Main app consumes
async def get_project_metrics(project_id: UUID):
    response = await http_client.get(
        f"{CATALOG_SERVICE_URL}/api/v1/metrics",
        params={"project_id": project_id}
    )
    return response.json()
```

### Asynchronous: Events

```python
# Catalog service publishes
await publish_to_message_queue({
    "type": "catalog.sync.completed",
    "project_id": str(project_id),
    "metrics_count": 42
})

# Main app subscribes
async def handle_sync_completed(message):
    # Update UI, send notifications, etc.
```

## Maintaining Consistency

### 1. Shared Types

Keep shared types in atoms:

```python
# atoms/types/common.py
class MetricReference(BaseModel):
    """Used across services for metric references."""
    id: UUID
    name: str
    project_id: UUID
```

### 2. API Contracts

Use OpenAPI/Swagger for contracts:

```python
# Generate from FastAPI
from fastapi.openapi.utils import get_openapi

openapi_schema = get_openapi(
    title="Catalog Service",
    version="1.0.0",
    routes=app.routes
)
```

### 3. Event Schemas

Document all events:

```python
# atoms/events/schemas.py
class CatalogMetricCreated(BaseEvent):
    type: Literal["catalog.metric.created"]
    metric_id: UUID
    name: str
    project_id: UUID
```

## Common Pitfalls and Solutions

### Pitfall 1: Extracting Too Early

**Problem:** Extracting before understanding boundaries
**Solution:** Wait until molecular contexts naturally emerge

### Pitfall 2: Shared Database

**Problem:** Services sharing database tables
**Solution:** Each service owns its data; sync via events

### Pitfall 3: Chatty Services

**Problem:** Too many cross-service calls
**Solution:** Review boundaries; consider merging or caching

### Pitfall 4: Distributed Transactions

**Problem:** Trying to maintain ACID across services
**Solution:** Embrace eventual consistency; use sagas

## Monitoring and Observability

As you scale, add:

1. **Distributed Tracing**
   ```python
   from opentelemetry import trace
   
   tracer = trace.get_tracer(__name__)
   
   with tracer.start_as_current_span("catalog.list_metrics"):
       # Operation
   ```

2. **Service Mesh**
   - Use Istio/Linkerd for service communication
   - Automatic retries, circuit breaking, load balancing

3. **Centralized Logging**
   - Ship logs to ELK/Datadog
   - Correlate with trace IDs

## Decision Framework

Ask these questions before scaling:

1. **Do we need to scale?**
   - Is the monolith actually failing?
   - Can we optimize instead?

2. **What's the smallest extraction?**
   - Start with one context
   - Learn from the experience

3. **How will services communicate?**
   - Synchronous for queries
   - Asynchronous for commands

4. **How will we handle failures?**
   - Circuit breakers
   - Retries
   - Fallbacks

## Real-World Example

Here's how a real company scaled:

**Month 1:** Single monolith, 3 developers
**Month 6:** 3 molecular contexts emerge
**Year 1:** Extract billing (compliance needs)
**Year 1.5:** Extract catalog (scaling needs)  
**Year 2:** 5 services, 30 developers
**Today:** 12 services, clear boundaries, happy teams

The key? They evolved naturally, extracting only when pain justified complexity.

## Summary

Atomic Architecture scales by:
1. Starting simple (monolith)
2. Organizing into contexts
3. Extracting when needed
4. Maintaining shared patterns

No rewrites. No big bang migrations. Just natural evolution.

Next: [Microservice Extraction Guide →](./MICROSERVICE_EXTRACTION.md)