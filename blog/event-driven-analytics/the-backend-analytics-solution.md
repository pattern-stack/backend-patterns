# Fixing Analytics by Fixing the Backend: A Manifesto

## The Problem: Why Analytics is Always Broken

### The Traditional Data Flow Disaster

Here's what happens in every organization:

```
Backend Team                    Analytics Team                   Business Users
    │                               │                                │
    ├── Builds models              ├── Gets Fivetran dump          ├── "Why don't our 
    │   without thinking           │   of production tables        │    numbers match?"
    │   about analytics            │                               │
    │                              ├── Sees `rental.price`         ├── "Why does revenue
    ├── Adds calculated            │   and assumes it's            │    change when we
    │   fields for                 │   the source of truth         │    re-run reports?"
    │   "convenience"              │                               │
    │                              ├── Builds complex SQL          ├── "Which dashboard
    ├── Changes schema             │   to "fix" the data           │    is correct?"
    │   whenever needed            │                               │
    │                              ├── Creates 47 versions         │
    └── "Not my problem"           │   of the same metric         │
                                   │                               │
                                   └── Everything breaks           └── Loses trust
                                       next sprint                     in data
```

## The Root Cause: Domain Pollution

### Example: The Rental Price Catastrophe

In your rental system, here's what went wrong:

```python
# What the backend team built
class Rental(Model):
    id: UUID
    start_date: date
    end_date: date
    price: Decimal  # ← THE ORIGINAL SIN
```

But `price` isn't an attribute of a rental! It's:
- **Calculated** by the rating engine
- **Mutable** based on rules
- **Point-in-time** specific
- **Owned** by a different domain

### What Analytics Sees

```sql
-- In sh_public.rental (Fivetran copy)
SELECT 
    rental_id,
    price,  -- Looks so innocent!
    created_at
FROM rentals;
```

Analytics engineers think: "Great! Revenue = SUM(price)!"

### The Cascade of Failure

1. **Price changes** when rating rules update
2. **Historical reports change** because price is mutable
3. **Nobody knows** price is calculated, not stored
4. **Analytics builds workarounds** with snapshots
5. **47 different "revenue" metrics** emerge
6. **Trust dies**

## The Solution: Domain-Driven Events

### Step 1: Respect Domain Boundaries

```python
# Rental domain - ONLY rental concerns
class Rental(Model):
    id: UUID
    start_date: date
    end_date: date
    # NO PRICE - not rental's concern!

# Rating domain - owns price calculation
class RatingService:
    def calculate_price(self, rental: Rental) -> PriceCalculation:
        rules = self.get_active_rules(rental.start_date)
        return rules.calculate(rental)
```

### Step 2: Emit Proper Domain Events

```python
# When rental is created
await publish_event(RentalCreated(
    entity_id=rental.id,
    entity_type="rental",
    data={
        "start_date": rental.start_date,
        "end_date": rental.end_date,
        # NO PRICE!
    }
))

# When price is calculated (separate domain!)
await publish_event(RentalPriceCalculated(
    entity_id=calculation.id,
    entity_type="price_calculation",
    data={
        "rental_id": rental.id,
        "amount": calculation.amount,
        "rule_group_id": calculation.rule_group_id,
        "calculated_at": now(),
        "valid_from": calculation.valid_from,
        "valid_until": calculation.valid_until
    }
))
```

### Step 3: Analytics Gets Clean Data

Now analytics MUST understand the domain:

```sql
-- Revenue is clearly point-in-time
SELECT 
    r.rental_id,
    r.start_date,
    pc.amount as price,
    pc.calculated_at,
    pc.valid_from,
    pc.valid_until
FROM rental_created_events r
JOIN rental_price_calculated_events pc 
    ON r.entity_id = pc.data->>'rental_id'
WHERE pc.calculated_at <= report_date
  AND pc.valid_from <= report_date
  AND pc.valid_until >= report_date;
```

## The Framework Solution: Backend Patterns

### Core Principle: Events as Analytics Schema

```python
# Base event structure enforces good patterns
class DomainEvent(BaseModel):
    # What happened
    event_type: str  # "rental.created"
    
    # What it happened to
    entity_id: UUID
    entity_type: str  # Forces domain thinking!
    
    # Domain data only
    data: Dict[str, Any]  # ONLY this entity's data
    
    # Relationships (IDs only!)
    related: Dict[str, Union[UUID, List[UUID]]]
    
    # Analytics metadata
    metadata: EventMetadata  # Tracking, not domain data
```

### The Magic: Domain Boundaries Enforced

```python
# This becomes IMPOSSIBLE
class BadRentalEvent(DomainEvent):
    data: {
        "rental_id": UUID,
        "price": Decimal,  # ❌ Type system prevents this!
        "customer_name": str  # ❌ Not rental's data!
    }

# This is the only way
class RentalCreatedEvent(DomainEvent):
    entity_type: str = "rental"
    data: RentalData  # Typed to ONLY rental fields

class PriceCalculatedEvent(DomainEvent):  
    entity_type: str = "price_calculation"  # Different domain!
    data: PriceData  # Can only contain price fields
```

## The Result: Analytics That Just Works

### Before: Analytics Engineer's Nightmare
- 17 different "price" fields across tables
- Historical reports change daily
- Revenue calculations in 47 places
- 6-month project to add a new metric
- Nobody trusts the data

### After: Clean Domain Events
- Single source of truth per concept
- Immutable event history
- Revenue = SUM(price_calculated_events)
- New metrics in hours, not months
- Data means what it says

## Implementation Strategy

### Phase 1: Start with Events
1. Add event publishing to existing code
2. Respect domain boundaries in events
3. Start streaming to analytics
4. Build reports from events, not tables

### Phase 2: Refactor Models
1. Remove calculated fields from models
2. Move calculations to proper domains
3. Make models represent true attributes
4. Let events carry the calculations

### Phase 3: Full Framework Adoption
1. Use Backend Patterns framework
2. Typed events with validation
3. Automatic analytics integration
4. Domain concepts flow end-to-end

## The Payoff

### Technical Wins
- **Correct by construction** - Can't build wrong
- **Single source of truth** - Events are canonical
- **Change-resistant** - Schema evolution handled
- **Self-documenting** - Events explain the business

### Business Wins
- **Trust in data** - Numbers don't randomly change
- **Faster insights** - No translation layer
- **Reduced costs** - No redundant processing
- **Happy analysts** - Working with clean data

## The Bottom Line

**You can't fix analytics by adding more SQL. You fix analytics by modeling the domain correctly at the source.**

When backend engineers understand that their seemingly innocent `rental.price` field will spawn 1,241,321 scheduled jobs and 47 different revenue calculations, they'll think twice.

When they use a framework that makes domain pollution impossible, they won't even have the option to screw it up.

That's the vision: Make correct data modeling the path of least resistance, and analytics becomes trivial.

## Call to Action

Stop treating analytics as a separate problem. It's not. It's a symptom of poor domain modeling.

Start treating events as your analytics schema. Not an afterthought. Not a nice-to-have. The core of your data strategy.

Build backends that respect domains, and your analytics will respect you back.