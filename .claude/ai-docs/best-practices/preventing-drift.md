# Preventing Implementation Drift

This document outlines strategies to prevent implementation from drifting away from ticket specifications.

## What is Implementation Drift?

Implementation drift occurs when the actual code diverges from what was specified in tickets. This can happen due to:

- Ambiguous requirements
- Over-specified tickets becoming outdated
- Implementers making different assumptions
- Lack of review against tickets
- Changing requirements during implementation

## Early Prevention Strategies

### 1. Clear Ticket Writing

**Use Architecture References**
```markdown
✅ GOOD: "Implement following the molecules API facade pattern"
❌ BAD: "Create a class that handles permissions"
```

**Specify Location Clearly**
```markdown
✅ GOOD: "Create app/molecules/apis/player_stats_api.py"
❌ BAD: "Add API layer somewhere"
```

**Define Boundaries**
```markdown
✅ GOOD: "This ticket covers CRUD operations only, not bulk import"
❌ BAD: "Implement player stats management"
```

### 2. Implementation Plans

Create detailed plans BEFORE tickets:
```bash
# Use planning workflow
/plan-implementation

# Creates ai-docs/implementation-plan-{feature}.md
# Reference this in tickets
```

### 3. Validation Points

Build in checkpoints during implementation:

```python
# In code comments
# TODO(HOOP-XX): Following ticket requirement for permission checking
# As specified in ticket, using role-based access control

# Document deviations immediately
# TODO(HOOP-XX): Deviating from ticket - using caching for performance
# Ticket didn't specify but needed for 100ms response time requirement
```

## During Implementation

### 1. Continuous Validation

**Check imports match architecture**
```bash
# Script to validate layer dependencies
find app/molecules -name "*.py" -exec grep -l "from app.organisms" {} \;
# Should return nothing (molecules can't import from organisms)
```

**Verify file locations**
```bash
# Compare ticket paths to actual
grep -r "app/" ticket.md | sort > ticket_paths.txt
find app -name "*.py" | sort > actual_paths.txt
diff ticket_paths.txt actual_paths.txt
```

### 2. Pattern Compliance

**Create pattern checkers**
```python
# test_architecture.py
def test_api_facade_pattern():
    """Ensure all API facades follow pattern"""
    api_files = glob.glob("app/molecules/apis/*_api.py")
    for file in api_files:
        content = open(file).read()
        assert "class.*API:" in content
        assert "self.service = " in content
        assert "permission" in content.lower()
```

### 3. Regular Syncs

**Daily checks**
- Re-read ticket before continuing work
- Check for ticket updates/comments
- Validate work against acceptance criteria

**Before commits**
```bash
# Pre-commit hook
#!/bin/bash
echo "Checking implementation against ticket..."
# Run architecture validation
# Check file locations
# Verify no circular imports
```

## Common Drift Patterns

### 1. Location Drift

**How it happens**
```
Ticket: Create app/atoms/security/auth.py
Dev thinking: "This uses the User model, so I'll put it near users"
Result: app/molecules/auth/dependencies.py
```

**Prevention**
- Explicit paths in tickets
- Architecture diagrams
- Review before implementing

### 2. Scope Creep

**How it happens**
```
Ticket: Basic CRUD operations
Dev thinking: "While I'm here, I'll add caching and bulk operations"
Result: 3x the scope, untested edge cases
```

**Prevention**
- Clear "Out of Scope" section in tickets
- Create follow-up tickets for additional ideas
- Stick to acceptance criteria

### 3. Pattern Deviation

**How it happens**
```
Ticket: Follow UserAPI pattern
Dev thinking: "I have a better way to structure this"
Result: New pattern that breaks consistency
```

**Prevention**
- Link to specific example files
- Code reviews against patterns
- Architecture tests

### 4. Dependency Violations

**How it happens**
```
Ticket: Implement in features layer
Dev thinking: "I need this util from molecules"
Result: features importing from molecules (wrong direction!)
```

**Prevention**
- Clear dependency diagrams
- Import validation tools
- Automated checks

## Detection Tools

### 1. Architecture Tests
```python
# Run regularly
pytest tests/test_architecture.py -v

# Tests check:
# - Import directions
# - File locations
# - Pattern compliance
# - No circular dependencies
```

### 2. Git Hooks
```bash
# .git/hooks/pre-commit
#!/bin/bash

# Check for architecture violations
python scripts/check_architecture.py

# Verify against ticket
python scripts/validate_ticket_compliance.py HOOP-XX
```

### 3. CI Pipeline
```yaml
# .github/workflows/architecture.yml
- name: Validate Architecture
  run: |
    make check-architecture
    make validate-dependencies
    make test-patterns
```

## Recovery Strategies

When drift is detected:

### 1. Document First
```python
# Add comment explaining drift
# DRIFT(HOOP-XX): Implemented caching not in original ticket
# Reason: Performance requirement discovered during testing
# TODO: Update ticket or create follow-up
```

### 2. Decide Direction
- **Fix Code**: Align implementation with ticket
- **Update Ticket**: Document the deviation
- **Create Follow-up**: For additional scope

### 3. Prevent Recurrence
- Update development guidelines
- Add specific test cases
- Improve ticket templates

## Best Practices

### 1. Ticket-Driven Development (TDD)
```
1. Read ticket
2. Create test from acceptance criteria
3. Implement to pass tests
4. Verify against ticket
5. Submit for review
```

### 2. Incremental Implementation
```
- Implement exactly what's in ticket first
- Get it reviewed
- Then add enhancements in separate commits
```

### 3. Communication
```markdown
# In PR description
## Ticket Compliance
- ✅ All requirements implemented
- ⚠️ Added caching (not in ticket, but needed for performance)
- ❌ Bulk import deferred to HOOP-YY
```

## Team Practices

### 1. Ticket Review Sessions
- Review tickets before sprint starts
- Clarify ambiguities
- Update based on discussion

### 2. Architecture Hours
- Weekly architecture review
- Catch drift early
- Share patterns and learnings

### 3. Pair Implementation
- One person reads ticket
- Other implements
- Real-time validation

## Metrics

Track drift to improve:

```markdown
## Drift Metrics

**Sprint 1**
- Tickets: 10
- Clean implementations: 7
- Minor drift: 2
- Major drift: 1

**Common Causes**
1. Unclear layer specification (3 cases)
2. Missing pattern references (2 cases)
3. Scope not bounded (1 case)

**Improvements Made**
- Updated ticket template
- Added layer field requirement
- Created pattern catalog
```

## Quick Reference

### Prevent Drift Checklist
- [ ] Clear file paths in ticket
- [ ] Architecture layer specified
- [ ] Pattern referenced with example
- [ ] Scope boundaries defined
- [ ] Dependencies listed
- [ ] Acceptance criteria measurable

### Detect Drift Checklist
- [ ] Files in specified locations
- [ ] Imports follow architecture
- [ ] Patterns match references
- [ ] No unauthorized scope additions
- [ ] All requirements met

### Fix Drift Checklist
- [ ] Document the deviation
- [ ] Decide: fix or update ticket
- [ ] Update tests to prevent recurrence
- [ ] Share learning with team

---

*Remember: Drift is not always bad, but it should always be intentional and documented.*