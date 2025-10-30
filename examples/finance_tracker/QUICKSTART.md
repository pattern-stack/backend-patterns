# Finance Tracker Demo - Quick Start Guide

## 🚀 Complete Workflow for Testing Event Tracking

### 1️⃣ Reset Database and Seed Data

```bash
make reset-y
```

This will:
- Drop all tables
- Recreate schema
- Seed with demo data (household, users, accounts, categories, transactions)
- Perform initial state transitions
- Wait for event persistence

**Expected output:**
```
✅ Schema created successfully
✅ Demo data seeded successfully
   • 1 Household
   • 3 Users
   • 4 Accounts
   • 11 Categories
   • 12 Transactions
```

---

### 2️⃣ Start the Development Server

```bash
make dev
```

This starts the FastAPI server with auto-reload on port 8000.

**Access points:**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

**Keep this running in a separate terminal!** The server needs to stay alive for events to persist properly.

---

### 3️⃣ Connect DataGrip to Database

**Connection Settings:**
```
Host:     localhost
Port:     5432
Database: finance_tracker_demo
User:     pattern_stack
Password: password
```

**Open these tables for live monitoring:**
- `system_events` - All event tracking
- `transactions` - Transaction data and states
- `user_households` - Membership relationships

---

### 4️⃣ Run Interactive Demo

**In a new terminal:**
```bash
make demo       # Direct DB access - Fast, no server needed
make demo-api   # API client - Tests real endpoints (server must be running)
```

Both demos work! Choose based on what you want to test:
- **`make demo`** - Fast, direct database access, full control
- **`make demo-api`** - Tests real API, no model imports needed

This launches an interactive menu where you can:

1. **View pending transactions** - See all transactions in 'pending' state
2. **Assign category** - Generates `change` event for `subcategory_id_changed`
3. **Activate transaction** - Generates `state` event for `pending → active` transition
4. **View events** - See all events for a specific transaction
5. **View all events** - See recent system-wide events

---

### 5️⃣ Watch Events in DataGrip

**After each action in the interactive demo, refresh DataGrip to see:**

#### View State Transitions:
```sql
SELECT
    event_category,
    event_type,
    state_from,
    state_to,
    TO_CHAR(timestamp, 'HH24:MI:SS') as time,
    event_metadata->>'reference_number' as transaction_ref
FROM system_events
WHERE event_category = 'state'
ORDER BY timestamp DESC;
```

#### View All Transaction Events:
```sql
SELECT
    TO_CHAR(timestamp, 'HH24:MI:SS') as time,
    event_category,
    event_type,
    state_from,
    state_to,
    field_name,
    event_metadata->>'reference_number' as ref
FROM system_events
WHERE entity_type = 'Transaction'
ORDER BY timestamp DESC;
```

#### View Event Summary:
```sql
SELECT
    event_category,
    COUNT(*) as count,
    COUNT(DISTINCT entity_id) as unique_entities
FROM system_events
GROUP BY event_category
ORDER BY count DESC;
```

---

## 📊 What Events You'll See

### When Assigning a Category:

```
event_category | event_type                     | field_name
---------------|--------------------------------|---------------
change         | transaction.subcategory_id_changed | subcategory_id
```

### When Activating a Transaction:

```
event_category | event_type              | state_from | state_to
---------------|-------------------------|------------|----------
state          | transaction.state_changed| pending    | active
change         | transaction.state_changed| NULL       | NULL
```

### Initial Seed Creates:

```
event_category | event_type           | entity_type
---------------|----------------------|-------------
business       | transaction.created  | Transaction
business       | account.created      | Account
business       | category.created     | Category
```

---

## 🔧 Makefile Commands Reference

### Quick Commands
```bash
make reset-y    # Reset DB and seed (no confirmation)
make dev        # Start server with auto-reload
make demo       # Run interactive demo
make status     # Show system status
make info       # Show connection info
```

### Database Commands
```bash
make db-shell        # Open PostgreSQL shell
make db-events       # Show recent events
make db-transactions # Show recent transactions
```

### Shortcuts
```bash
make r    # Alias for reset-y
make d    # Alias for dev
make i    # Alias for demo (interactive)
```

### All-in-One
```bash
make workflow    # Reset DB + start dev server
make quick-start # Same as workflow
```

---

## 🎯 Typical Testing Session

**Terminal 1:**
```bash
cd /Users/dug/Projects/pattern-stack/backend-patterns/examples/finance_tracker
make reset-y  # Reset and seed
make dev      # Start server
```

**Terminal 2:**
```bash
cd /Users/dug/Projects/pattern-stack/backend-patterns/examples/finance_tracker
make demo     # Run interactive demo
```

**DataGrip:**
```sql
-- Keep this query open and refresh after each action
SELECT
    TO_CHAR(timestamp, 'HH24:MI:SS') as time,
    event_category,
    event_type,
    state_from || ' → ' || state_to as state_change,
    event_metadata->>'reference_number' as txn_ref
FROM system_events
ORDER BY timestamp DESC
LIMIT 20;
```

---

## 🔍 Key Points

1. **Server must be running** - Events use fire-and-forget async emission. The event loop needs to stay alive for persistence to complete.

2. **Wait 2-3 seconds** - After performing actions, wait a moment before refreshing DataGrip to see the events.

3. **Event categories:**
   - `state` - State machine transitions
   - `change` - Field modifications
   - `business` - Entity lifecycle events

4. **Check metadata** - The `event_metadata` JSON field contains additional context like reference numbers and allowed next states.

5. **Filter by entity_id** - To see all events for a specific transaction, filter by its UUID.

---

## 🐛 Troubleshooting

**No events appearing?**
```bash
make status  # Check if DB has any events
```

**Server not starting?**
```bash
# Clear environment variables that might conflict
unset CORS_ALLOW_ORIGINS CORS_ALLOW_CREDENTIALS CORS_ALLOW_METHODS CORS_ALLOW_HEADERS
make dev
```

**Database connection issues?**
```bash
docker ps | grep postgres  # Verify PostgreSQL is running
make db-shell              # Test direct connection
```

**Want to start fresh?**
```bash
make reset-y  # Wipes everything and reseeds
```

---

## 📚 Additional Resources

- **Scripts README**: [scripts/README.md](scripts/README.md)
- **Main README**: [README.md](README.md)
- **API Docs**: http://localhost:8000/docs (when server is running)

---

## 💡 Pro Tips

1. Use DataGrip's **auto-refresh** feature to automatically update query results

2. Set up a **saved query** for the event view so you can refresh it quickly

3. Use the **transaction reference number** to track events across the system

4. Enable **server logs** with `make server-debug` to see detailed event emission

5. The interactive demo shows event counts after each action - compare with DataGrip!

---

**Happy Testing! 🎉**
