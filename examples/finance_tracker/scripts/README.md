# Finance Tracker Scripts - README

## Two Ways to Interact with the Database

This folder contains two demo scripts that illustrate **different architectural approaches** to database access:

### 1️⃣ **Direct Database Access** (`interactive_demo.py`)

**How it works:**
- Creates its own SQLAlchemy session
- Works directly with model objects
- Commits changes to database
- **Requires all models to be imported** (FK resolution)

**Use when:**
- Writing admin scripts
- Testing in isolation
- Running migrations
- Batch data processing

**Run:**
```bash
make demo
```

**Code example:**
```python
from examples.finance_tracker.features import Transaction, Category

# Direct model manipulation
transaction.subcategory_id = category.id
await session.commit()
```

**Pros:**
- ✅ Fast (no HTTP overhead)
- ✅ Full database control
- ✅ No server needed

**Cons:**
- ❌ Must import all models (FK resolution issue)
- ❌ No API validation
- ❌ Bypasses auth/middleware

---

### 2️⃣ **API Client Approach** (`api_demo.py`)

**How it works:**
- Makes HTTP calls to running FastAPI server
- Server handles all database operations
- **No model imports needed!** (server already loaded them)

**Use when:**
- Building production clients
- Testing API endpoints
- Simulating real-world usage
- External integrations

**Run:**
```bash
# Terminal 1: Start server
make dev

# Terminal 2: Run API demo
make demo-api
```

**Code example:**
```python
import httpx

# HTTP API calls - no models!
async with httpx.AsyncClient() as client:
    response = await client.patch(
        f"http://localhost:8000/api/transactions/{txn_id}",
        json={"subcategory_id": category_id}
    )
```

**Pros:**
- ✅ No model imports needed
- ✅ Uses real API validation
- ✅ Tests auth/middleware
- ✅ Same as production clients

**Cons:**
- ❌ Slower (HTTP overhead)
- ❌ Server must be running
- ❌ Limited to available endpoints

---

## The Foreign Key Import Issue

### **Why `interactive_demo.py` Needs Model Imports**

When you create your own database session (direct access), SQLAlchemy needs ALL model classes in memory to resolve foreign key relationships:

```python
# This works
from examples.finance_tracker.features import Transaction, Category

# This fails with NoReferencedTableError
from examples.finance_tracker.features.transactions.models import Transaction
# Account model not imported → FK to accounts.id unresolved!
```

### **Why `api_demo.py` Doesn't Need Imports**

The FastAPI server imports everything at startup:

```python
# In organisms/api/app.py - runs when server starts
from examples.finance_tracker.organisms.api.routers import (
    accounts,      # ← Imports Account model
    categories,    # ← Imports Category model
    transactions,  # ← Imports Transaction model
)
# All models already in memory before any request!
```

Your API client just sends JSON over HTTP - no models needed!

---

## Comparison Table

| Feature | `interactive_demo.py` | `api_demo.py` |
|---------|----------------------|---------------|
| **Model Imports** | Required (centralized registry) | Not needed |
| **Server Required** | No | Yes |
| **Speed** | Fast (direct DB) | Slower (HTTP) |
| **Validation** | Manual | Automatic (Pydantic) |
| **Auth** | Bypassed | Enforced |
| **Use Case** | Admin/testing | Production clients |

---

## Which Should You Use?

### **For Development/Testing**
→ Use `interactive_demo.py` (direct DB access)
- Faster iteration
- Full control
- No server setup

### **For Production-Like Testing**
→ Use `api_demo.py` (API calls)
- Tests real endpoints
- Validates API behavior
- Closer to real usage

### **For CI/CD Pipelines**
→ Use direct DB access with service layer
```python
from examples.finance_tracker.features import TransactionService

service = TransactionService()
await service.create(db, data)
```

---

## The Centralized Model Registry Pattern

Both scripts benefit from the centralized registry in `features/__init__.py`:

**Before (scattered imports):**
```python
# In every script - repetitive!
from examples.finance_tracker.features.accounts.models import Account
from examples.finance_tracker.features.categories.models import Category
from examples.finance_tracker.features.transactions.models import Transaction
# ... 7+ lines
```

**After (centralized):**
```python
# Clean single import
from examples.finance_tracker.features import Transaction, Category
```

See [SQLALCHEMY_FK_RESOLUTION.md](../SQLALCHEMY_FK_RESOLUTION.md) for detailed explanation.

---

## Running the Demos

### **Option 1: Direct Database Access**
```bash
cd examples/finance_tracker
make reset-y    # Reset and seed database
make demo       # Run interactive demo
```

### **Option 2: API Client**
```bash
# Terminal 1
cd examples/finance_tracker
make reset-y    # Reset and seed database
make dev        # Start API server

# Terminal 2
make demo-api   # Run API demo
```

---

## Event Tracking

Both demos support event tracking, but the approach differs:

### **Direct DB Access** (`interactive_demo.py`)
- Events emitted synchronously via `transition_to()`
- Uses fire-and-forget async emission
- Needs DATABASE_URL environment variable
- Wait 2-3 seconds for persistence

### **API Client** (`api_demo.py`)
- Events emitted by server on state changes
- Server handles all event persistence
- Events tracked immediately
- No manual waiting needed

---

## Summary

| Aspect | Direct DB | API Client |
|--------|-----------|------------|
| **Import models?** | Yes (from centralized registry) | No |
| **Server needed?** | No | Yes |
| **Best for?** | Admin scripts, testing | Production clients |
| **Speed** | Faster | Slower |
| **Validation** | Manual | Automatic |
| **Event tracking** | Fire-and-forget | Server-handled |

**TL;DR:** Use `demo` for quick testing, use `demo-api` to simulate real clients!
