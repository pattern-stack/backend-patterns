# Backend Patterns

A framework for building data-correct-by-construction applications where proper domain modeling automatically produces proper analytics.

## 🎯 The Vision

Traditional data flow creates a broken telephone game:
```
Backend (mixed domains) → Database (denormalized) → Analytics (reconstructed) → Reports (wrong)
```

Backend Patterns enforces a better way:
```
Backend (clean domains) → Events (domain-pure) → Analytics (automatic) → Reports (correct)
```

## 🏗️ Architecture

Backend Patterns uses **Atomic Architecture** - a four-layer pattern that enforces clean boundaries and unidirectional dependencies:

```
Organisms (Interface Layer)      # HTTP, CLI, GraphQL endpoints
    ↓
Molecules (Orchestration Layer)  # Cross-feature workflows, permissions
    ↓
Features (Domain Layer)          # Business logic, single domain focus
    ↓
Atoms (Foundation Layer)         # Shared utilities, infrastructure
```

## 🚀 Key Innovation: Events ARE Analytics

Our event system isn't just for application state - it's the foundation for analytics that maintains domain integrity end-to-end.

```python
# Traditional approach - analytics reconstructs meaning
class Order:
    price: Decimal  # But what about discounts?
    status: str     # But what about history?

# Our approach - events capture complete business context
class OrderCompleted(DomainEvent):
    event_type = "order.completed"
    entity_id: UUID  # order_id
    entity_type = "order"
    data: {
        "total_amount": Decimal,
        "discounts_applied": List[Discount],
        "items": List[OrderItem]
        # Complete context at time of event
    }
```

## 📦 What's Included

### Core Patterns
- **Atomic Architecture** - Clean, scalable layer separation
- **Domain-Driven Events** - Events that respect domain boundaries
- **Molecular Contexts** - Microservice-ready boundaries
- **Dependency Injection Hybrid** - Simple for simple cases, powerful when needed

### Documentation
- Architecture guides and examples
- Pattern documentation with real-world examples
- AI collaboration guides
- Migration strategies

### Coming Soon
- Event system implementation (atoms/shared/events)
- Base feature templates
- Testing patterns
- CLI scaffolding tools

## 🎓 Getting Started

1. **Understand the Architecture**
   - Start with [docs/00-START-HERE.md](docs/00-START-HERE.md)
   - Read [The Atomic Vision](docs/01-START-HERE/THE_ATOMIC_VISION.md)
   - Review [Architecture Summary](docs/01-START-HERE/ARCHITECTURE_SUMMARY.md)

2. **Learn the Patterns**
   - [Domain-Driven Events](docs/03-PATTERNS/DOMAIN_DRIVEN_EVENTS.md) - Critical for analytics
   - [Molecular Contexts](docs/03-PATTERNS/MOLECULAR_CONTEXTS.md) - Microservice boundaries
   - [Event System Design](docs/03-PATTERNS/EVENT_SYSTEM_GLOBAL.md) - Pragmatic implementation

3. **See Examples**
   - [Catalog Context](docs/04-EXAMPLES/catalog_context/) - Complete molecular context example
   - [Feature Templates](docs/03-PATTERNS/FEATURE_MODULE_TEMPLATE_V2.md) - Standard structure

## 🔑 Core Principles

1. **Domain Boundaries are Sacred** - Events contain data from ONE domain only
2. **Events are First-Class** - Not logs, not afterthoughts, but core domain concepts
3. **Analytics is Automatic** - Proper domain modeling = proper analytics
4. **Simple Things Simple** - Direct instantiation for simple cases, DI for complex

## 🚧 Current Status

This is an active framework extraction from production systems. We're currently:
- Documenting patterns discovered in real applications
- Building the foundational event system
- Creating templates and generators
- Preparing for package publication

## 🤝 Contributing

This framework is being extracted from real-world applications. Contributions welcome, especially:
- Real-world examples of domain modeling challenges
- Event patterns for different industries
- Testing strategies
- Documentation improvements

## 📄 License

MIT - See [LICENSE](docs/LICENSE)

---

*Backend Patterns - Because analytics problems are domain modeling problems in disguise.*