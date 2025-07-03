# Advanced Topics

This section covers scaling, migration, and microservice extraction - topics you'll need as your application grows.

## 📚 Topics

### [Scaling with Atomic](./SCALING_WITH_ATOMIC.md)
How to scale from monolith to microservices following the natural evolution path.

### [Microservice Extraction](./MICROSERVICE_EXTRACTION.md)
Step-by-step guide to extracting molecular contexts as independent services.

### [Migration Guide](./MIGRATION_GUIDE.md)
How to migrate existing codebases to Atomic Architecture incrementally.

### [Performance Patterns](./PERFORMANCE_PATTERNS.md)
Caching, query optimization, and performance considerations at scale.

### [Event-Driven Patterns](./EVENT_DRIVEN_PATTERNS.md)
Advanced event patterns for distributed systems.

## 🎯 When You Need This Section

You should explore these topics when:

- Your monolith is becoming hard to deploy
- Different features need different scaling characteristics
- Teams want to deploy independently
- You're migrating from another architecture
- Performance becomes a primary concern

## 📊 Scaling Decision Matrix

| Symptom | Solution | Guide |
|---------|----------|-------|
| Slow deployments | Extract slow-changing features | [Microservice Extraction](./MICROSERVICE_EXTRACTION.md) |
| Team conflicts | Create molecular contexts | [Scaling Guide](./SCALING_WITH_ATOMIC.md) |
| Performance issues | Add caching layers | [Performance Patterns](./PERFORMANCE_PATTERNS.md) |
| Complex workflows | Event-driven architecture | [Event-Driven Patterns](./EVENT_DRIVEN_PATTERNS.md) |

Remember: Don't optimize prematurely. These patterns are for when you actually feel the pain.