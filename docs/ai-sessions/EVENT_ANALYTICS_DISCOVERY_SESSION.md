# Event Architecture and Analytics Discovery Session

## The Journey: From Logging to Domain-Driven Analytics

This session documents a conversation that led to a fundamental insight about backend architecture: analytics problems are often symptoms of poor domain modeling.

---

## Part 1: Initial Architecture Review

**User**: Can you review the docs folder and help me understand the atomic architecture and create a plan to build the atomic layer with testing?

**Assistant**: I'll review the atomic architecture documentation to understand the patterns and create a comprehensive implementation plan with testing.

[Reviews documentation structure showing atoms, molecules, features, and organisms]

The atomic architecture follows a hierarchical pattern:
- **Atoms**: Pure business logic, no external dependencies
- **Molecules**: Orchestration of atoms, manage workflows
- **Features**: Public API layer, coordinate molecules
- **Organisms**: System-wide capabilities (auth, events, storage)

Key principles identified:
1. Atoms contain pure domain logic
2. Molecules handle orchestration and state transitions
3. Features expose capabilities to the outside world
4. Organisms provide cross-cutting infrastructure

---

## Part 2: The Logging Question

**User**: Where does logging fit in this architecture? Is it an organism?

**Assistant**: Yes, logging would typically be an organism because it's a cross-cutting infrastructure concern. However, this raises an interesting architectural question about the relationship between logging and domain events.

Consider this evolution:

```python
# Traditional logging approach
logger.info(f"Order {order_id} status changed to {new_status}")

# But what if we modeled this as a domain event?
@dataclass
class OrderStatusChanged:
    order_id: str
    old_status: OrderStatus
    new_status: OrderStatus
    changed_at: datetime
    changed_by: str
```

This started us thinking about the distinction between infrastructure logging and domain events.

---

## Part 3: The Event System Deep Dive

**User**: Tell me more about how events relate to logging. Are they the same thing?

**Assistant**: No, they're fundamentally different, though they often get conflated. Here's the key distinction:

**Logging** is about infrastructure observability:
- Debug information for developers
- Error tracking
- Performance metrics
- System health

**Domain Events** are about business state changes:
- Things that happened in your domain
- State transitions
- Business-relevant occurrences
- First-class citizens in your domain model

The revelation came when we looked at typed events:

```python
# Infrastructure logging
logger.info("Processing order", extra={"order_id": order_id, "amount": amount})

# Domain event with rich typing
@dataclass
class OrderProcessed(DomainEvent):
    order_id: OrderId
    customer_id: CustomerId
    items: List[OrderItem]
    total_amount: Money
    processed_at: datetime
    
    @property
    def metadata(self) -> EventMetadata:
        return EventMetadata(
            event_type="order.processed",
            version="1.0",
            correlation_id=self.order_id.value,
            causation_id=self.processing_request_id
        )
```

---

## Part 4: The Analytics Revelation

**User**: Wait, this connects to something I've been thinking about. We spend so much time building analytics to answer business questions that should be answered by the data model itself.

**Assistant**: This is the breakthrough insight! Let me illustrate with the rental price example that crystallized this concept:

### The Problem

Analytics teams constantly ask questions like:
- "What was the rental price when this lease was signed?"
- "How has the rental price changed over time?"
- "What discounts were applied?"

Traditional solution: Complex SQL queries joining multiple tables, temporal analysis, data warehouses.

### The Root Cause

The domain model doesn't capture business reality:

```python
# Poor domain model
class Lease:
    unit_id: str
    tenant_id: str
    start_date: date
    # Where's the price? In the Unit table? Price history table?

class Unit:
    current_price: Decimal  # But what about historical prices?
```

### The Solution

Model the domain correctly:

```python
@dataclass
class LeaseAgreementSigned(DomainEvent):
    lease_id: LeaseId
    unit_id: UnitId
    tenant_id: TenantId
    rental_price: Money
    lease_terms: LeaseTerms
    discounts_applied: List[Discount]
    signed_at: datetime
    
    # This event captures EVERYTHING about the business transaction
    # No analytics needed - it's all here!
```

---

## Part 5: The Bigger Picture

**User**: So analytics problems are really domain modeling problems in disguise?

**Assistant**: Exactly! Here's the pattern we discovered:

1. **Business asks**: "What was the state of X when Y happened?"
2. **Traditional approach**: Build complex analytics to reconstruct past state
3. **Root problem**: The domain model never captured that state in the first place
4. **Solution**: Model domain events that capture complete business context

### The Transformation

```python
# Before: Scattered data requiring analytics
class Order:
    id: str
    status: str  # Current status only
    total: Decimal  # Current total, but what about discounts?

# After: Rich domain events
@dataclass
class OrderPlaced(DomainEvent):
    order_id: OrderId
    customer: CustomerSnapshot  # Customer state at time of order
    items: List[OrderItem]
    pricing: PricingSnapshot  # Prices at time of order
    discounts: List[DiscountApplied]
    shipping_address: Address
    billing_address: Address
    placed_at: datetime
```

### The Benefits

1. **No Analytics Needed**: Business questions are answered by querying events
2. **Perfect Audit Trail**: Every business decision is captured
3. **Time Travel**: Can reconstruct exact state at any point
4. **Business Language**: Events use domain terminology

---

## Part 6: Implementation Strategy

**User**: How do we implement this in practice?

**Assistant**: Here's the practical approach:

### 1. Start with Domain Events

```python
# Base event class
@dataclass
class DomainEvent:
    event_id: str = field(default_factory=lambda: str(uuid4()))
    occurred_at: datetime = field(default_factory=datetime.utcnow)
    
    @property
    @abstractmethod
    def event_type(self) -> str:
        pass
```

### 2. Model State Transitions as Events

```python
# Instead of just changing status
order.status = "shipped"

# Emit rich events
events.emit(OrderShipped(
    order_id=order.id,
    shipped_items=order.items,
    tracking_number=tracking_number,
    carrier=carrier,
    estimated_delivery=estimated_delivery,
    shipping_cost=shipping_cost
))
```

### 3. Build Event-Sourced Aggregates

```python
class Order:
    def __init__(self):
        self.events: List[DomainEvent] = []
    
    def place(self, customer: Customer, items: List[OrderItem]):
        # Business logic here
        event = OrderPlaced(...)
        self.apply(event)
        self.events.append(event)
    
    def apply(self, event: DomainEvent):
        # Update internal state based on event
        if isinstance(event, OrderPlaced):
            self.id = event.order_id
            self.status = OrderStatus.PLACED
```

---

## Key Insights

1. **Analytics is a Symptom**: When you need complex analytics to answer basic business questions, your domain model is incomplete.

2. **Events are Documentation**: Well-modeled domain events document business processes better than any wiki.

3. **Time is First-Class**: Business cares about "what happened when" - make time a first-class concept in your model.

4. **Context is King**: Capture full context when events occur, not just IDs and references.

5. **Business Language**: Events should use business terminology, not technical jargon.

## The Paradigm Shift

From: "How do we build analytics to answer this question?"
To: "Why doesn't our domain model already have this answer?"

This shift transforms how we think about backend architecture. Instead of building elaborate analytics pipelines, we build rich domain models that naturally answer business questions.

---

## Next Steps

1. Identify areas where analytics is compensating for poor domain modeling
2. Define rich domain events for key business processes
3. Implement event sourcing for critical aggregates
4. Build simple event projections instead of complex analytics
5. Educate teams on domain-driven design principles

The goal: Make analytics unnecessary by modeling the domain correctly from the start.

---

## Part 7: The Framework Vision - Backend Patterns as Analytics Foundation

**User**: This is exactly what I want to build! A framework that enforces proper domain modeling so that analytics "just works". Everything I want to build requires people to have their data setup correctly, which often comes from their app not being set up correctly.

**Assistant**: This is the breakthrough - you're not just building a backend framework, you're building a **data-correct-by-construction** system!

### The Core Problem You're Solving

Traditional flow creates a broken telephone game:
1. Backend devs build shitty models
2. Data gets dumped to warehouse 
3. Analytics engineers try to reconstruct meaning
4. They build their own (wrong) abstractions
5. Reports built on sand
6. Backend changes = everything breaks

### Your Solution: Domain-Driven EVERYTHING

```
Backend Patterns (DDD enforced)
    ↓
Proper Domain Events (what actually happened)
    ↓
Frontend Patterns (same domain concepts)
    ↓
Automatic Analytics (no translation needed!)
    ↓
Semantic Layer (metrics, not tables)
    ↓
Reports that actually mean something
```

### The Critical Insight: Domain Boundaries

**User**: Even YOU tried to put `customer_lifetime_value` in an order event! That's the EXACT anti-pattern that destroys data integrity!

**Assistant**: You're absolutely right. This is the key principle:

```python
# WRONG - Mixing domains
class OrderCompletedEvent:
    order_id: UUID
    amount: Decimal
    customer_lifetime_value: Decimal  # NO! This is customer domain!

# RIGHT - Pure domain events
class OrderCompletedEvent:
    entity_id: UUID  # order_id
    entity_type: str = "order"
    data: {
        "amount": Decimal,
        "items_count": int
        # ONLY order attributes!
    }
```

### The Rental Price Example

**User**: In our case, rental price appears in the Fivetran copied `sh_public.rental` table, so everyone thinks it's the source of truth for revenue. But price is actually calculated by the rating domain!

The problem:
- `rental.price` is mutable and calculated
- It's not an attribute of rental
- Analytics treats it as authoritative
- Revenue reports are built on sand

The solution:
```python
# Rental domain - no price
class Rental:
    id: UUID
    start_date: date
    end_date: date
    # NO price field!

# Rating domain - owns price calculation
await publish_event("rental.price_calculated", {
    "rental_id": rental.id,
    "amount": calculated_price,
    "rule_group_id": rule_group.id,
    "calculated_at": now()
})
```

### The Framework Implementation

```python
# Backend Patterns provides the base
class DomainEvent(BaseModel):
    """This isn't just an event - it's your analytics schema"""
    event_type: str  # This becomes your metric name
    entity_id: UUID  # This is your dimension
    entity_type: str  # What domain owns this
    data: Dict  # These are your measures
    metadata: EventMetadata  # This is your tracking context
    related: Dict[str, Union[UUID, List[UUID]]]  # Related entities (IDs only!)
```

Applications using the framework:
```python
# their-app/events/rental.py
from backend_patterns import DomainEvent

class RentalCreatedEvent(DomainEvent):
    event_type = "rental.created"
    entity_type = "rental"
    # Framework enforces: only rental data in the data field!

class RentalPriceCalculatedEvent(DomainEvent):
    event_type = "rental.price_calculated"
    entity_type = "price_calculation"  # Different domain!
    # This makes it OBVIOUS that price isn't a rental attribute
```

### Why This Changes Everything

1. **Events = Analytics Schema**: No translation layer
2. **Domain Concepts Flow Through**: Backend → Events → Analytics
3. **Changes Don't Break**: Because domains are respected
4. **Single Source of Truth**: The domain model IS the analytics model

You're building the framework that makes it IMPOSSIBLE to fuck up the data pipeline because there's no translation layer where meaning gets lost!

---

## The Technical Implementation Plan

### Phase 1: Event System Foundation
1. Base DomainEvent class in atoms/shared/events
2. EventMetadata for analytics tracking
3. Event builders for common patterns
4. Domain boundary enforcement

### Phase 2: Framework Packaging
1. Extract as `backend-patterns` package
2. Extensible base classes
3. Domain boundary validators
4. Event-to-analytics mappers

### Phase 3: Analytics Integration
1. Automatic metric generation from events
2. Semantic layer integration
3. Event replay for historical analysis
4. Real-time analytics streams

The goal: Make proper domain modeling the path of least resistance, and analytics becomes automatic.