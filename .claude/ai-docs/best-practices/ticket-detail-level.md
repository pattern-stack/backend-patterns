# Ticket Detail Level Guidelines

This document defines the appropriate level of detail for Linear tickets to prevent drift while providing sufficient guidance.

## The Goldilocks Principle

Tickets should be **"just right"** - not too vague, not too specific.

### ❌ Too Vague
```markdown
## Overview
Implement player stats.

## Requirements
- Add stats
- Make it work
```
**Problems**: No architectural guidance, unclear scope, multiple interpretations possible

### ❌ Too Specific
```markdown
## Overview
Implement player stats using PostgreSQL table with columns: id UUID, player_id INT, game_id INT...

## Implementation
```python
class PlayerStats(Base):
    __tablename__ = "player_stats"
    id = Column(UUID, primary_key=True)
    # ... 50 lines of code
```
**Problems**: Code becomes outdated, limits flexibility, causes copy-paste errors

### ✅ Just Right
```markdown
## Overview
Implement player statistics tracking as an adjacent feature using prefix pattern.

## Architecture
- Layer: features/player_stats/
- Pattern: Adjacent feature with prefix naming
- Reference: Similar to how user_preferences extends users

## Requirements
1. Track statistics per game
2. Support aggregation by time period
3. Integrate with existing player feature via foreign key
```

## What to Include

### 1. Architectural Context ✅
- Which layer (atoms/features/molecules/organisms)
- Which patterns to follow
- Existing examples to reference
- Dependency rules

### 2. Functional Requirements ✅
- What the feature should do
- Business rules to implement
- User-facing behavior
- Integration points

### 3. Technical Constraints ✅
- Performance requirements
- Security considerations
- Compatibility needs
- Known limitations

### 4. Acceptance Criteria ✅
- Measurable outcomes
- Test requirements
- Documentation needs
- Quality metrics

## What to Exclude

### 1. Implementation Code ❌
Don't include actual code snippets:
```python
# DON'T DO THIS IN TICKETS
def calculate_stats(player_id: int):
    return db.query(...)
```

### 2. Database Schemas ❌
Don't specify exact table structures:
```sql
-- DON'T DO THIS IN TICKETS
CREATE TABLE player_stats (
    id UUID PRIMARY KEY,
    player_id INTEGER NOT NULL,
    ...
);
```

### 3. Specific Technology Choices ❌
Unless critical to requirements:
- "Use Redis for caching" ❌
- "Implement caching for performance" ✅

### 4. Internal Implementation Details ❌
- Class names (unless following pattern)
- Method signatures
- Variable names
- Algorithm specifics

## Pattern References vs Code

### Good: Pattern Reference ✅
```markdown
## Architecture
Follow the API Facade pattern as seen in UserAPI:
- Permission checking in facade
- Delegation to service layer
- Field filtering based on roles
```

### Bad: Code Template ❌
```markdown
## Implementation
Create this structure:
```python
class PlayerStatsAPI:
    def __init__(self):
        self.service = PlayerStatsService()
    
    def get_stats(self, player_id: int):
        # Implementation here
```

## Handling Complexity

### For Simple Features
Keep it minimal:
```markdown
## Overview
Add email validation to user registration.

## Requirements
- Validate email format
- Check for existing emails
- Return appropriate error messages

## Architecture
- Update UserService validation logic
- Follow existing validation patterns
```

### For Complex Features
Add more context without code:
```markdown
## Overview
Implement real-time game scoring system with event-driven updates.

## Architecture
- Layer: features/scoring/ with event handlers
- Pattern: Event-driven with eventual consistency
- Integration: Subscribe to game events, publish score updates

## Technical Approach
1. Event subscription for game updates
2. Score calculation engine
3. Caching layer for performance
4. WebSocket updates for real-time

## Phases
- Phase 1: Core scoring logic
- Phase 2: Real-time updates
- Phase 3: Historical analytics
```

## Decision Points

Include decisions that need to be made:

### Good Example ✅
```markdown
## Open Questions
1. Caching strategy for stats:
   - Option A: Cache individual player stats (simpler)
   - Option B: Cache aggregated team stats (better performance)
   - Recommendation: Start with A, optimize to B if needed
```

### Bad Example ❌
```markdown
## Implementation Details
Use Redis with key pattern "stats:{player_id}:{period}" and TTL of 3600 seconds
```

## AI Agent Considerations

When writing tickets for AI implementation:

### 1. Provide Context, Not Code
- ✅ "Follow the established service pattern"
- ❌ "Copy this exact service class"

### 2. Reference Existing Patterns
- ✅ "Similar to UserAPI in molecules/apis/"
- ❌ "Create exactly like this: [code]"

### 3. Focus on Requirements
- ✅ "Must handle concurrent updates safely"
- ❌ "Use database locks with SELECT FOR UPDATE"

### 4. Allow Implementation Flexibility
- ✅ "Optimize for read performance"
- ❌ "Must use materialized views"

## Examples by Ticket Type

### Feature Addition
```markdown
Focus on: WHAT it does, WHERE it fits, WHICH patterns
Avoid: HOW to code it
```

### Bug Fix
```markdown
Focus on: WHAT's broken, WHY it's broken, WHAT correct behavior is
Avoid: Exact code changes
```

### Refactoring
```markdown
Focus on: Current problems, desired architecture, patterns to follow
Avoid: Step-by-step refactoring instructions
```

### Performance
```markdown
Focus on: Performance goals, constraints, measurement criteria
Avoid: Specific optimization techniques
```

## Review Checklist

Before finalizing a ticket, check:
- [ ] No code snippets included
- [ ] Architecture clearly specified
- [ ] Patterns referenced, not defined
- [ ] Requirements focus on "what" not "how"
- [ ] Flexibility for implementation choices
- [ ] Clear acceptance criteria
- [ ] Appropriate for 1-3 days of work

---

*Remember: Tickets are contracts for WHAT to build, not instructions for HOW to build.*