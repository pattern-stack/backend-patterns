---
tags: [patterns, events, domain-driven, analytics]
aliases: ["Domain Events", "Event Analytics", "Domain Boundaries"]
created: 2025-07-04
---

# Domain-Driven Events Pattern

> [!warning] Critical Pattern
> This pattern is fundamental to Backend Patterns. It enforces domain boundaries that ensure
> data integrity from backend through analytics. Violating these patterns breaks the entire
> data pipeline.

## The Core Principle

**Events must respect domain boundaries**. An event about an order contains ONLY order data. Never mix domains in a single event.

## The Problem This Solves

Traditional data flow:
```
Backend (mixed domains) → Database (denormalized) → Analytics (reconstructed) → Reports (wrong)
```

Our approach:
```
Backend (clean domains) → Events (domain-pure) → Analytics (automatic) → Reports (correct)
```

## Implementation

### Base Event Structure

```python
# atoms/shared/events/types.py
from pydantic import BaseModel, Field
from datetime import datetime
from uuid import UUID, uuid4
from typing import Dict, Any, Optional, Union, List

class EventMetadata(BaseModel):
    """Analytics-ready tracking context."""
    # Identity tracking
    anonymous_id: Optional[str] = None
    session_id: Optional[UUID] = None
    device_id: Optional[str] = None
    
    # Source tracking
    source: Optional[str] = None  # "web", "api", "cli", "system"
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    app_version: Optional[str] = None
    environment: Optional[str] = None
    
    # Analytics context (Segment replacement!)
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    referrer: Optional[str] = None
    
    # Request context
    request_id: Optional[UUID] = None
    
    class Config:
        extra = "forbid"  # Prevent random fields

class DomainEvent(BaseModel):
    """
    Base event that enforces domain boundaries.
    
    This is your analytics schema - events become metrics automatically.
    """
    # Identity
    event_id: UUID = Field(
        default_factory=uuid4,
        description="Unique event identifier"
    )
    event_type: str = Field(
        description="Dot-notation event type (e.g., 'order.completed')"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the event occurred"
    )
    
    # Subject - what this event is about (single domain!)
    entity_id: Optional[UUID] = Field(
        default=None,
        description="Primary entity this event is about"
    )
    entity_type: Optional[str] = Field(
        default=None,
        description="Type of entity (order, customer, etc.)"
    )
    
    # Context - who/where
    organization_id: UUID = Field(
        description="Organization context (required for all events)"
    )
    user_id: Optional[UUID] = Field(
        default=None,
        description="User who triggered the event"
    )
    
    # Payload - domain-specific data
    data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Event payload - ONLY attributes of this entity/domain"
    )
    metadata: EventMetadata = Field(
        default_factory=EventMetadata,
        description="Technical/analytics context"
    )
    related: Dict[str, Union[UUID, List[UUID]]] = Field(
        default_factory=dict,
        description="Related entity IDs - NOT their data!"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "event_type": "order.completed",
                "entity_id": "123e4567-e89b-12d3-a456-426614174000",
                "entity_type": "order",
                "organization_id": "123e4567-e89b-12d3-a456-426614174000",
                "data": {
                    "total_amount": 99.99,
                    "items_count": 3,
                    "payment_method": "credit_card"
                },
                "related": {
                    "customer_id": "123e4567-e89b-12d3-a456-426614174000"
                }
            }
        }
```

## Domain Boundary Examples

### ✅ CORRECT: Pure Domain Events

```python
# Order domain event
class OrderCompletedEvent(DomainEvent):
    event_type: str = "order.completed"
    entity_type: str = "order"
    
    class DataModel(BaseModel):
        total_amount: Decimal
        items_count: int
        payment_method: str
        completed_at: datetime
    
    data: DataModel  # Type-safe, domain-pure

# Customer domain event (separate!)
class CustomerUpgradedEvent(DomainEvent):
    event_type: str = "customer.upgraded"
    entity_type: str = "customer"
    
    class DataModel(BaseModel):
        old_tier: str
        new_tier: str
        lifetime_value: Decimal  # This belongs here!
    
    data: DataModel
```

### ❌ WRONG: Mixed Domain Events

```python
# DON'T DO THIS - Mixing order and customer data
class OrderCompletedEvent(DomainEvent):
    event_type: str = "order.completed"
    data: {
        "total_amount": Decimal,
        "customer_lifetime_value": Decimal,  # NO! Customer domain!
        "customer_tier": str,  # NO! Customer domain!
        "items_count": int
    }
```

## Real-World Example: Rental Pricing

The problem everyone gets wrong:

```python
# WRONG - Price as rental attribute
class Rental(Base):
    id: UUID
    price: Decimal  # This is CALCULATED, not an attribute!
    
# Analytics sees rental.price and thinks it's authoritative
# Revenue reports are now built on mutable, calculated data
```

The correct approach:

```python
# Rental domain - no price
class RentalCreatedEvent(DomainEvent):
    event_type = "rental.created"
    entity_type = "rental"
    data: {
        "start_date": date,
        "end_date": date,
        "unit_id": UUID
        # NO PRICE!
    }

# Rating domain - owns price calculation
class RentalPriceCalculatedEvent(DomainEvent):
    event_type = "rental.price_calculated"
    entity_type = "price_calculation"  # Different domain!
    data: {
        "amount": Decimal,
        "calculation_type": str,
        "rules_applied": List[str],
        "valid_from": datetime,
        "valid_until": datetime
    }
    related: {
        "rental_id": UUID  # Links to rental without mixing domains
    }
```

Now analytics MUST understand the domain model:
- Rentals don't have prices
- Prices are calculated by the rating domain
- Revenue comes from price calculations, not rentals

## Event Patterns

### Single Entity Event
```python
await publish_event(
    CustomerCreatedEvent(
        entity_id=customer.id,
        organization_id=org_id,
        user_id=current_user.id,
        data=CustomerCreatedData(
            email=customer.email,
            tier="free"
        ),
        metadata=EventMetadata(
            source="api",
            ip_address=request.client.host
        )
    )
)
```

### Bulk Operation Event
```python
await publish_event(
    DomainEvent(
        event_type="customers.bulk_imported",
        entity_type="import_job",
        entity_id=import_job_id,
        organization_id=org_id,
        data={
            "total_count": 1000,
            "success_count": 950,
            "error_count": 50
        },
        related={
            "customer_ids": successfully_imported_ids  # Just IDs!
        }
    )
)
```

### Relationship Event
```python
await publish_event(
    DomainEvent(
        event_type="user.assigned_to_team",
        entity_id=user_id,
        entity_type="user",
        organization_id=org_id,
        data={
            "role": "member",
            "permissions": ["read", "write"]
        },
        related={
            "team_id": team_id,  # Don't include team data!
            "assigned_by_user_id": admin_id
        }
    )
)
```

## Analytics Integration

Because events respect domain boundaries:

1. **Events = Metrics**: Each event type becomes a metric
2. **No Translation**: Domain concepts flow directly to analytics
3. **Automatic Dimensions**: entity_type, organization_id are natural dimensions
4. **Clean Measures**: data fields become measures
5. **Proper Joins**: related IDs force correct data modeling

Example metric from events:
```sql
-- Automatic metric: order_completed
SELECT 
    DATE_TRUNC('day', timestamp) as date,
    organization_id,
    COUNT(*) as order_count,
    SUM((data->>'total_amount')::decimal) as revenue,
    AVG((data->>'items_count')::int) as avg_items_per_order
FROM events
WHERE event_type = 'order.completed'
GROUP BY 1, 2

-- Customer metrics stay separate (as they should!)
SELECT 
    organization_id,
    data->>'new_tier' as tier,
    COUNT(*) as upgrade_count,
    AVG((data->>'lifetime_value')::decimal) as avg_ltv
FROM events
WHERE event_type = 'customer.upgraded'
GROUP BY 1, 2
```

## Implementation Checklist

- [ ] Every event has exactly ONE entity_type
- [ ] data contains ONLY attributes of that entity
- [ ] Related entities use IDs in related field
- [ ] No calculated fields from other domains
- [ ] Event types follow domain.action pattern
- [ ] Metadata captures analytics context
- [ ] Events are immutable after creation

## Common Mistakes

1. **Denormalizing for Convenience**
   - "Let's add customer_name to order events for easier queries"
   - NO! This breaks when customer name changes

2. **Calculated Fields**
   - "Let's add current_balance to transaction events"
   - NO! Balance is calculated, not an attribute of a transaction

3. **Kitchen Sink Events**
   - "Let's put everything in one big event"
   - NO! This makes it impossible to understand domains

4. **Missing Context**
   - "We only need the IDs"
   - NO! Capture full context when events occur

## Benefits

1. **Data Integrity**: Domain boundaries prevent inconsistencies
2. **Clear Ownership**: Each event has one domain owner
3. **Evolution**: Domains can evolve independently
4. **Analytics**: No complex ETL needed
5. **Debugging**: Events tell complete stories
6. **Compliance**: Clear data lineage for audits

## Next Steps

1. Review existing models for domain violations
2. Define events for each domain operation
3. Implement type-safe event classes
4. Build event-to-metric mappings
5. Replace complex analytics with event queries

Remember: If you need complex analytics to answer basic business questions, your events aren't capturing the right domain concepts.