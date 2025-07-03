---
tags: [patterns, molecular-contexts, workflows, readable-docs]
aliases: ["Molecular Contexts", "Workflow Organization", "Orchestration Story"]
created: 2024-01-02
---

# The Molecular Contexts Story: How Workflows Found Their Home

## The Problem That Started It All

Let me paint you a picture. You've built a beautiful backend using Atomic Architecture. Your features are clean, your atoms are shared, your APIs are organized. But then you look at your molecules layer:

```
molecules/
├── apis/
│   ├── user_api.py
│   ├── billing_api.py
│   └── metrics_api.py
├── workflows/
│   ├── sync_all_metrics.py
│   ├── refresh_catalog.py
│   ├── calculate_usage.py
│   ├── generate_invoices.py
│   ├── sync_external_data.py
│   ├── cleanup_old_data.py
│   └── ... 20 more files ...
```

Those workflows are just... hanging out. No organization. No clear ownership. It's like having a drawer full of important tools but no way to find the right one.

## The Conversation That Changed Everything

Here's what I told my AI collaborator:

> "I've struggled with a way of organizing workflows in the past, and the annoyance of knowing they're just hanging out alongside actual molecules/facades"

This wasn't a theoretical problem. This was real frustration from building actual systems.

## The Insight: Molecular Contexts

What if we could group related orchestration logic together? Not by technical function, but by **business context**?

Think about it:
- Some workflows belong together (sync metrics + refresh catalog)
- Some facades work on the same domain (catalog API + catalog workflows)
- Teams naturally form around these groupings

This led to **Molecular Contexts** - domain-like entities in the molecules layer that house related facades and workflows.

## The Evolution of the Solution

### First Attempt: Just Group Them

My initial thought was simple - just put related stuff in folders:

```
molecules/
├── catalog/
│   ├── api.py
│   └── workflows.py
```

But this felt incomplete. How do we handle workflows that should be internal vs. those that other parts of the system need?

### The Revelation: Public vs Private

The breakthrough came when thinking about team boundaries:

> "We can group workflows within these super domains and can expose private workflows directly to the domain's api facade, and we can have public workflows that we can package to an external workflow module"

This led to a cleaner structure:

```
molecules/
└── catalog_context/
    ├── api_facade.py        # Public API operations
    ├── workflow_facade.py   # Public workflow operations
    └── workflows/
        ├── __init__.py
        ├── sync_metrics.py  # Private - only for this context
        └── public/
            └── full_refresh.py  # Public - exposed via facade
```

### The Final Touch: Class Methods for Clean APIs

The last piece of the puzzle was making it developer-friendly:

> "Simple passthrough for public class methods... cleanly exposes methods for dev qol + readability"

Instead of complex instantiation, we use class methods:

```python
# Clean usage in organisms
from app.molecules.catalog_context import CatalogWorkflows

result = await CatalogWorkflows.refresh_full_catalog(db, org_id, user)
```

## Why This Matters

### For Small Teams

Even with 3-5 developers, molecular contexts help by:
- Organizing workflows logically
- Making code discoverable
- Preventing the "junk drawer" effect

### For Growing Teams

As you scale to 10+ developers:
- Teams can own entire contexts
- Clear boundaries prevent conflicts
- Private workflows stay private

### For Large Organizations

With multiple teams and services:
- Contexts become natural service boundaries
- Teams have autonomy within their context
- Public interfaces are clearly defined

## Real-World Example: The Catalog Context

Let's say you're building a data catalog system. You have:

**Features:**
- Metrics (definitions, calculations)
- Tables (schemas, columns)
- Lineage (dependencies)

**Workflows needed:**
- Sync metrics from DBT
- Refresh table schemas
- Calculate lineage graph
- Full catalog rebuild

Without molecular contexts, these workflows scatter. With them:

```python
# molecules/catalog_context/workflow_facade.py
class CatalogWorkflows:
    """Public workflows for catalog operations."""
    
    @classmethod
    async def refresh_full_catalog(cls, db, org_id, user):
        """Complete catalog refresh - public workflow."""
        # This is what external systems call
        
    @classmethod
    async def sync_project_metrics(cls, db, project_id, user):
        """Sync specific project - wraps private workflow."""
        # This uses internal workflows but exposes a clean API
```

The API facade can use private workflows directly:

```python
# molecules/catalog_context/api_facade.py
from .workflows import QuickSyncWorkflow  # Private workflow

class CatalogAPI:
    async def create_metric_with_sync(self, db, data, user):
        # Create the metric
        metric = await self._create_metric(db, data)
        
        # Use private workflow for immediate sync
        workflow = QuickSyncWorkflow()
        await workflow.execute(db, metric.project_id)
        
        return metric
```

## The Patterns That Emerged

### 1. Dual Facade Pattern
- **API Facade**: Synchronous operations, CRUD, queries
- **Workflow Facade**: Asynchronous operations, orchestration

### 2. Public/Private Workflows
- **Private**: Internal to context, fast iteration
- **Public**: Stable interface, versioned, documented

### 3. Context Boundaries
- Group by business domain, not technical function
- Align with team ownership
- Consider future service extraction

## Common Questions We Solved

### "Should it be one facade or two?"

Two facades is cleaner:
- API facade for request/response operations
- Workflow facade for async orchestration
- Clear separation of concerns

### "What about shared workflows?"

If multiple contexts need it, it's probably:
- A public workflow in one context
- Or needs its own context (e.g., `integration_context`)

### "How do we prevent contexts from growing too large?"

When a context gets too big:
- It might be two contexts
- Or it's ready to be a microservice
- The pain guides the solution

## The Bigger Picture

Molecular Contexts aren't just about organization. They're about:

1. **Team Autonomy**: Clear ownership boundaries
2. **Service Evolution**: Natural extraction points
3. **Code Discovery**: Developers find what they need
4. **Complexity Management**: Complexity stays contained

## The Philosophy

This pattern embodies our core philosophy:

- **Start Simple**: Begin with one or two contexts
- **Grow Naturally**: Add contexts as domains emerge
- **Extract When Ready**: Contexts become services
- **Stay Pragmatic**: Organization serves the team, not vice versa

## Looking Forward

As your system grows:

1. **Monolith Phase**: Contexts organize your molecules
2. **Extraction Phase**: Contexts guide service boundaries
3. **Microservices Phase**: Each service has its own contexts
4. **Network Phase**: Contexts communicate across services

The pattern scales with you.

---

> [!quote] The Moment of Validation
> "LOVE LOVE LOVE THIS" - That's when you know a pattern solves a real problem.

*Part of Backend Patterns v0.2.0 - Born from real frustration, built for real solutions*