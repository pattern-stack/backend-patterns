# Code Migration Workflow for Pattern Stack

## Overview

This document outlines the standardized process for migrating code from domain-specific applications (like FantasyHoops) to the Pattern Stack framework. Each migration follows a compartmentalized approach with clean CI and proper commit/PR management.

## Pre-Migration Checklist

### 1. Component Classification
Before starting any migration, answer these questions:

**Q: What layer does this component belong to?**
- [ ] **Atoms** - Shared utilities, infrastructure, no business logic
- [ ] **Features** - Domain models and data services (CRUD operations)
- [ ] **Molecules** - Business logic orchestration (entities, workflows, APIs)
- [ ] **Organisms** - HTTP/API endpoints

**Q: What type of component is this?**
- [ ] Model/Schema (data structure)
- [ ] Service (business logic)
- [ ] Utility (helper functions)
- [ ] Configuration (settings)
- [ ] Infrastructure (database, security, etc.)

**Q: What are the dependencies?**
- List all imports from the source code
- Identify which are already in Pattern Stack
- Identify which need to be migrated first
- Identify which are external packages

## Migration Workflow Steps

### Step 1: Dependency Analysis
```bash
# 1. Create a new branch for the migration
git checkout -b migrate-{component-name}

# 2. Analyze dependencies in source file
grep -E "^(from|import)" path/to/source/file.py

# 3. Check if dependencies exist in Pattern Stack
ls -la app/{atoms,features,molecules,organisms}/
```

**Decision Point:**
- If dependencies don't exist → Migrate dependencies first
- If dependencies exist → Proceed with migration

### Step 2: Create Target Structure
```bash
# 1. Determine target location based on layer
TARGET_DIR="app/{layer}/{module}/"

# 2. Create directory if needed
mkdir -p $TARGET_DIR

# 3. Create __init__.py if needed
touch $TARGET_DIR/__init__.py
```

### Step 3: Extract and Generalize Code

**Q&A for Code Generalization:**

1. **Domain-Specific References**
   - Q: Does the code contain any domain-specific names (e.g., "fantasy", "NBA", "league")?
   - A: Replace with generic terms or make configurable

2. **Hardcoded Values**
   - Q: Are there any hardcoded values that should be configurable?
   - A: Move to settings or make them parameters

3. **External Service Dependencies**
   - Q: Does the code depend on external services (APIs, databases)?
   - A: Abstract behind interfaces or configuration

### Step 4: Write Tests First (TDD Approach)

```bash
# 1. Create test file structure
mkdir -p tests/{layer}/{module}/
touch tests/{layer}/{module}/test_{component}.py

# 2. Write test skeleton
cat > tests/{layer}/{module}/test_{component}.py << EOF
import pytest
from tests.base import BaseServiceTest  # or BaseAPITest

class Test{ComponentName}:
    """Tests for {component_name}."""
    
    def test_{method}_success(self):
        """Test successful {method} operation."""
        # TODO: Implement test
        pass
        
    def test_{method}_validation_error(self):
        """Test {method} with invalid input."""
        # TODO: Implement test
        pass
EOF

# 3. Run tests (should fail)
make test-unit
```

### Step 5: Implement the Component

**Implementation Checklist:**
- [ ] Remove all domain-specific code
- [ ] Follow existing code patterns in the layer
- [ ] Add proper type hints
- [ ] Add docstrings
- [ ] Ensure proper error handling
- [ ] Follow naming conventions

### Step 6: Validate Architecture

```bash
# 1. Check import rules
python -m tests.utils.AtomicArchitectureValidator app/{layer}/{module}/{component}.py

# 2. Run linting
make lint

# 3. Run type checking
make typecheck

# 4. Run atomic lint (when available)
make atomic-lint
```

### Step 7: Test Coverage

```bash
# 1. Run tests with coverage
make test

# 2. Check coverage report
make coverage-report

# 3. Ensure new code has >90% coverage
```

### Step 8: Integration Testing

**Q: Does this component need integration tests?**
- If it touches the database → Yes
- If it makes external API calls → Yes
- If it's pure business logic → Usually no

```bash
# Run integration tests if applicable
make test-integration
```

### Step 9: Update Documentation

**Documentation Checklist:**
- [ ] Update layer README if needed
- [ ] Add usage examples
- [ ] Document any new patterns introduced
- [ ] Update API documentation if applicable

### Step 10: Commit and PR Process

```bash
# 1. Stage changes
git add app/{layer}/{module}/ tests/{layer}/{module}/

# 2. Commit with descriptive message
git commit -m "feat: migrate {component_name} to {layer} layer

- Extract {component_name} from {source_project}
- Remove domain-specific logic
- Add comprehensive tests
- Achieve {X}% test coverage"

# 3. Push branch
git push -u origin migrate-{component-name}

# 4. Create PR
gh pr create --title "feat: migrate {component_name} to Pattern Stack" \
  --body "$(cat <<EOF
## Summary
- Migrates {component_name} from {source_project} to Pattern Stack
- Adds to {layer} layer as generic implementation
- Includes comprehensive test coverage

## Changes
- [ ] Remove domain-specific code
- [ ] Add proper type hints and docstrings
- [ ] Implement unit tests with {X}% coverage
- [ ] Pass all quality checks (lint, typecheck, atomic-lint)

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass (if applicable)
- [ ] Architecture validation passes
- [ ] Manual testing completed

## Migration Notes
{Any special considerations or decisions made during migration}
EOF)"
```

## Component-Specific Workflows

### Migrating an Atom Component

1. **Identify the atom type:**
   - `shared/` - Event system, infrastructure
   - `config/` - Settings and configuration
   - `data/` - Database utilities
   - `security/` - Auth utilities
   - `api/` - API utilities
   - `validators/` - Validation utilities
   - `exceptions/` - Custom exceptions

2. **Special considerations:**
   - Atoms should have NO business logic
   - Should be reusable across any domain
   - Should not import from higher layers

### Migrating a Feature

1. **Feature structure:**
   ```
   features/{feature_name}/
   ├── __init__.py
   ├── models.py      # SQLAlchemy models
   ├── schemas.py     # Pydantic schemas
   └── service.py     # CRUD operations
   ```

2. **Key questions:**
   - Q: Is this truly just data management?
   - Q: Are there any business rules? (If yes → move to molecules)
   - Q: Does it depend on other features? (If yes → refactor)

### Migrating a Molecule

1. **Molecule types:**
   - `entities/` - Domain objects with behavior
   - `workflows/` - Multi-step business processes
   - `apis/` - API facades with permissions

2. **Workflow example:**
   ```python
   class AuthWorkflow:
       def __init__(self, user_service: UserService, auth_service: AuthService):
           self._user_service = user_service
           self._auth_service = auth_service
           
       async def login(self, db: AsyncSession, username: str, password: str):
           # Orchestrate login flow
           pass
   ```

### Migrating an Organism

1. **API endpoint structure:**
   ```
   organisms/api/v1/
   ├── __init__.py
   ├── router.py     # Main router
   ├── deps.py       # Dependencies
   └── {endpoint}.py # Endpoint implementation
   ```

2. **Endpoint checklist:**
   - [ ] Use dependency injection
   - [ ] Proper error handling
   - [ ] OpenAPI documentation
   - [ ] Response models

## Quality Gates

Each migration must pass these quality gates before merging:

1. **Code Quality**
   - [ ] Passes `make lint`
   - [ ] Passes `make typecheck`
   - [ ] Passes `make atomic-lint`

2. **Test Coverage**
   - [ ] Unit test coverage > 90%
   - [ ] All tests pass
   - [ ] Integration tests where applicable

3. **Architecture**
   - [ ] No architecture violations
   - [ ] Follows layer dependencies
   - [ ] No cross-feature imports

4. **Documentation**
   - [ ] Code has docstrings
   - [ ] Complex logic is commented
   - [ ] Usage examples provided

## Common Pitfalls and Solutions

### Pitfall 1: Circular Dependencies
**Solution:** Review layer hierarchy, move shared code to atoms

### Pitfall 2: Domain Leakage
**Solution:** Use generic names, make domain-specific parts configurable

### Pitfall 3: Missing Tests
**Solution:** Write tests first, aim for 100% coverage of new code

### Pitfall 4: Cross-Feature Dependencies
**Solution:** Extract shared logic to atoms or create a molecule

## Migration Tracking

Track migrations in Linear with this template:

```
Title: Migrate {component_name} from {source}
Description:
- Component: {component_name}
- Source: {source_project}
- Target Layer: {atoms|features|molecules|organisms}
- Dependencies: {list any dependencies}

Acceptance Criteria:
- [ ] Code migrated and generalized
- [ ] Tests written with >90% coverage
- [ ] All quality checks pass
- [ ] PR approved and merged
```

## Questions to Answer Before Migration

### Component Analysis
1. What is the component's responsibility?
2. Which layer does it belong to?
3. What are its dependencies?
4. What domain-specific code needs to be removed?
5. What should be made configurable?

### Testing Strategy
1. What unit tests are needed?
2. Are integration tests required?
3. What edge cases should be tested?
4. What's the target coverage percentage?

### Integration Points
1. How will other components use this?
2. What interfaces/contracts are needed?
3. Are there any backward compatibility concerns?
4. What documentation is needed?

## Conclusion

Following this workflow ensures:
- Consistent code quality
- Proper architecture adherence
- Comprehensive testing
- Clean commit history
- Smooth PR reviews

Each migration strengthens the Pattern Stack framework while maintaining its architectural integrity.