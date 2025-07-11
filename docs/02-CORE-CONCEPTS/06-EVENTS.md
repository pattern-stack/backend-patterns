# Events - The Analytics Foundation

Events aren't just for tracking - they ARE your analytics solution. Every molecule operation publishes events that flow seamlessly into your data warehouse.

## The Revelation

Here's what changed everything: We realized that analytics problems aren't analytics problems. They're backend problems.

When your rental system has a `price` field that gets recalculated every time business rules change, and your analytics team builds 47 different revenue metrics trying to track "the real price," you don't have an analytics problem. You have a domain modeling problem.

## Events Must Respect Domain Boundaries

This is the cardinal rule. An event about a rental contains ONLY rental data. An event about a price calculation contains ONLY pricing data. Never, ever mix domains in a single event.

### The Anti-Pattern We All Built

```python
# What we used to do (and regret)
class Rental(Model):
    id: UUID
    start_date: date
    end_date: date
    price: Decimal  # THE ORIGINAL SIN
    customer_name: str  # ANOTHER SIN
    customer_tier: str  # AND ANOTHER
```

Analytics sees this and thinks: "Great! Everything I need in one place!" Six months later:
- Revenue reports change when you re-run them
- Customer names in rentals don't match current names
- Nobody knows which price is "the real price"
- 17 different teams have 17 different workarounds

### The Pattern That Changes Everything

```python
# Events respect domain boundaries
class RentalCreatedEvent(DomainEvent):
    event_type = "rental.created"
    entity_type = "rental"
    data = {
        "start_date": date,
        "end_date": date,
        "unit_id": UUID
        # NO PRICE! NO CUSTOMER DATA!
    }

class RentalPriceCalculatedEvent(DomainEvent):
    event_type = "rental.price_calculated"
    entity_type = "price_calculation"  # Different domain!
    data = {
        "amount": Decimal,
        "calculation_type": str,
        "rules_version": str,
        "valid_from": datetime,
        "valid_until": datetime
    }
    related = {
        "rental_id": UUID  # Links domains without mixing data
    }
```

## Events as the Primary Data Model

Here's the mental shift: Your database tables are just current state. Events are your source of truth.

### Traditional Flow (Broken)
```
Backend → Database → ETL → Warehouse → Transform → Analytics → Reports
   ↓         ↓         ↓        ↓          ↓           ↓          ↓
Domains   Denorm   Complex   More      Business    Wrong      Trust
Mixed     Tables    Logic    Tables     Logic      Numbers     Lost
```

### Event-Driven Flow (Working)
```
Backend → Events → Stream → Warehouse → Analytics → Reports
   ↓         ↓        ↓         ↓           ↓          ↓
Clean    Domain    Direct    Event      Simple     Correct
Domains   Pure     Flow      Store      Queries    Numbers
```

## Every Molecule Operation Publishes Events

This isn't optional. It's how the pattern works.

### In Your Service Layer

```python
# features/rentals/service.py
class RentalService:
    async def create_rental(self, data: RentalCreate) -> Rental:
        # Create the rental
        rental = Rental(**data.dict())
        await self.db.add(rental)
        
        # Always publish the event
        await publish_event(
            RentalCreatedEvent(
                entity_id=rental.id,
                organization_id=rental.organization_id,
                data={
                    "start_date": rental.start_date,
                    "end_date": rental.end_date,
                    "unit_id": rental.unit_id
                }
            )
        )
        
        return rental
```

### In Your Workflow Layer

```python
# molecules/pricing_context/workflows/calculate_rental_price.py
class CalculateRentalPriceWorkflow:
    async def execute(self, rental_id: UUID):
        rental = await self.get_rental(rental_id)
        rules = await self.get_active_rules(rental.start_date)
        
        # Calculate price
        calculation = rules.calculate(rental)
        
        # Always publish the calculation event
        await publish_event(
            RentalPriceCalculatedEvent(
                entity_id=calculation.id,
                organization_id=rental.organization_id,
                data={
                    "amount": calculation.amount,
                    "calculation_type": calculation.type,
                    "rules_version": rules.version,
                    "valid_from": calculation.valid_from,
                    "valid_until": calculation.valid_until
                },
                related={
                    "rental_id": rental.id
                }
            )
        )
```

## The Flow: Backend to Analytics

Let's trace a real example through the system.

### Step 1: User Creates Rental
```python
# API receives request
POST /api/rentals
{
    "start_date": "2024-03-01",
    "end_date": "2024-03-07",
    "unit_id": "unit-123"
}

# Service creates rental and publishes event
event = {
    "event_type": "rental.created",
    "entity_id": "rental-456",
    "entity_type": "rental",
    "timestamp": "2024-02-15T10:30:00Z",
    "data": {
        "start_date": "2024-03-01",
        "end_date": "2024-03-07",
        "unit_id": "unit-123"
    }
}
```

### Step 2: Price Calculation Triggered
```python
# Workflow calculates price and publishes event
event = {
    "event_type": "rental.price_calculated",
    "entity_id": "calc-789",
    "entity_type": "price_calculation",
    "timestamp": "2024-02-15T10:30:01Z",
    "data": {
        "amount": 350.00,
        "calculation_type": "seasonal",
        "rules_version": "2024.02.v1",
        "valid_from": "2024-02-15T10:30:01Z",
        "valid_until": null
    },
    "related": {
        "rental_id": "rental-456"
    }
}
```

### Step 3: Analytics Gets Clean Data
```sql
-- Revenue is now crystal clear
WITH rental_prices AS (
    SELECT 
        r.entity_id as rental_id,
        r.data->>'start_date' as start_date,
        p.data->>'amount' as price,
        p.data->>'calculation_type' as price_type,
        p.timestamp as calculated_at
    FROM events r
    JOIN events p ON p.data->>'rental_id' = r.entity_id
    WHERE r.event_type = 'rental.created'
      AND p.event_type = 'rental.price_calculated'
      AND p.timestamp <= '2024-02-28'  -- Point in time!
)
SELECT 
    DATE_TRUNC('month', start_date::date) as month,
    SUM(price::decimal) as revenue,
    COUNT(*) as rental_count
FROM rental_prices
GROUP BY 1;
```

## The Event Structure

Every event follows the same pattern:

```python
class DomainEvent:
    # Identity
    event_id: UUID  # Unique event identifier
    event_type: str  # "rental.created", "price.calculated"
    timestamp: datetime  # When it happened
    
    # Subject (single domain!)
    entity_id: UUID  # What this event is about
    entity_type: str  # "rental", "price_calculation"
    
    # Context
    organization_id: UUID  # Tenant context
    user_id: Optional[UUID]  # Who triggered it
    
    # Domain data only
    data: Dict[str, Any]  # ONLY this entity's attributes
    
    # Relationships (IDs only!)
    related: Dict[str, UUID]  # Links to other domains
    
    # Analytics metadata
    metadata: EventMetadata  # Tracking, source, etc.
```

## Real-World Example: The Pricing Saga

Here's the problem that drove this pattern home:

### The Old Way
```python
# Monday: Rental created with price
rental = Rental(
    id="rental-1",
    start_date="2024-03-01",
    end_date="2024-03-07",
    price=300.00  # Calculated at creation
)

# Tuesday: Business changes pricing rules
# All historical rentals now show different prices
# Revenue reports for March are now different
# CFO asks why revenue changed overnight
```

### The Event Way
```python
# Monday: Rental created (no price)
RentalCreatedEvent(entity_id="rental-1", ...)

# Monday: Price calculated
RentalPriceCalculatedEvent(
    entity_id="calc-1",
    data={"amount": 300.00, "rules_version": "v1"},
    related={"rental_id": "rental-1"}
)

# Tuesday: Rules change, rental repriced
RentalPriceCalculatedEvent(
    entity_id="calc-2",
    data={"amount": 350.00, "rules_version": "v2"},
    related={"rental_id": "rental-1"}
)

# Analytics can now answer:
# - What was the price on Monday? (300.00)
# - What is the current price? (350.00)
# - How did rule changes affect revenue? (Clear audit trail)
```

## Common Patterns

### State Changes
```python
# Order lifecycle
await publish_event("order.created", order_data)
await publish_event("order.payment_captured", payment_data)
await publish_event("order.fulfilled", fulfillment_data)
await publish_event("order.completed", completion_data)
```

### Calculations
```python
# Separate calculation from entity
await publish_event("subscription.created", subscription_data)
await publish_event("subscription.mrr_calculated", mrr_data)
await publish_event("subscription.seat_usage_calculated", usage_data)
```

### Relationships
```python
# Link without mixing
await publish_event(
    "user.assigned_to_team",
    data={"role": "admin"},
    related={"team_id": team.id, "assigned_by": admin.id}
)
```

## The Analytics Magic

Because events respect domains, analytics becomes trivial:

```sql
-- Events ARE your metrics
SELECT 
    event_type,
    COUNT(*) as count,
    DATE_TRUNC('day', timestamp) as date
FROM events
WHERE organization_id = ?
GROUP BY event_type, date;

-- Complex business questions become simple queries
-- "What's our MRR?" (not "which of 47 MRR calculations should I use?")
SELECT 
    SUM((data->>'amount')::decimal) as mrr
FROM events
WHERE event_type = 'subscription.mrr_calculated'
  AND timestamp = (
      SELECT MAX(timestamp)
      FROM events e2
      WHERE e2.event_type = 'subscription.mrr_calculated'
        AND e2.related->>'subscription_id' = events.related->>'subscription_id'
  );
```

## Best Practices

1. **One Domain Per Event** - Never mix rental and customer data
2. **Immutable History** - Events never change after creation
3. **Point-in-Time Truth** - Calculations include validity periods
4. **Rich Context** - Capture everything needed at event time
5. **Type Safety** - Use typed event classes, not raw dicts

## The Mindset Shift

Stop thinking of events as something you add for analytics. Start thinking of your database as a cache of current event state.

When you model domains correctly in events:
- Analytics teams stop building complex ETL
- Business users trust the numbers
- Engineers can change implementations without breaking reports
- New metrics take hours, not months

## Summary

Events aren't just a feature of Backend Patterns - they're the foundation that makes everything else work. When every molecule operation publishes domain-pure events, you get:

- **Correct by construction** - Can't mix domains
- **Analytics for free** - Events become metrics automatically
- **Time travel** - Full history of every change
- **Trust in data** - One source of truth

The rule is simple: Events must respect domain boundaries. The impact is profound: Analytics that actually works.

Next: [Putting It All Together →](./07-FULL-EXAMPLE.md)