# Feature Planning

Create a new plan to implement the `Feature` using the exact specified markdown `Plan Format`. Follow the `Instructions` to create the plan following Pattern Stack conventions.

## Variables
issue_number: $1
issue_json: $2

## Read
.claude/config/project-config.md

## Instructions

- **IMPORTANT**: You've just read `project-config.md` which contains ALL Pattern Stack context (paths, validation, architecture, docs references)
- IMPORTANT: You're writing a plan to implement a net new feature - you're creating the detailed plan, not implementing it yet
- Create the plan in the `specs/` directory with filename: `issue-{issue_number}-{descriptive-name}.md`
  - Replace `{descriptive-name}` with a short name based on the feature (e.g., "add-caching-layer", "implement-rate-limiting", "create-audit-log")
- Use the `Plan Format` below to create the plan
- Research the codebase to understand existing patterns and conventions
- IMPORTANT: Replace every <placeholder> in the `Plan Format` with specific implementation details
- Use `<ultrathink>` blocks: THINK HARD about the feature requirements, design, and implementation approach
- Follow existing patterns in the codebase - don't reinvent the wheel
- Design for extensibility and maintainability
- If you need a new library, use `uv add` and report it in the `Notes` section

### Research Strategy

Based on what you learned from `project-config.md`, research as needed:
- `CLAUDE.md` - If you need general project context
- Architecture docs - If you need deep architecture details
- Existing code in target layer - To follow established patterns
- Pattern guides - If implementing a specific pattern (Catalog, Actor, etc.)

## Plan Format

```md
# Feature: <feature name>

## Metadata
issue_number: `{issue_number}`
issue_json: `{issue_json}`

## Feature Description
<describe the feature in detail, including its purpose and value>

## User Story
As a <type of user>
I want to <action/goal>
So that <benefit/value>

## Problem Statement
<clearly define the specific problem or opportunity this feature addresses>

## Solution Statement
<describe the proposed solution approach and how it solves the problem>

## Architecture

### Target Layer
<which layer: Atoms, Features, Molecules, or Organisms>

### Layer Justification
<why this layer is appropriate based on Atomic Architecture rules>

### Dependencies
<list which layers/components this feature will depend on>

### Import Rules
<specify allowed imports based on target layer - reference project-config.md>

## Relevant Files

### Existing Files to Reference
<find and list existing files that demonstrate patterns this feature should follow>

- `path/to/example.py` - Why relevant (e.g., "Similar CRUD pattern", "Base class to extend")

### Files to Modify
<list files that need changes>

- `path/to/file.py` - What needs to change

### New Files to Create
<list new files this feature will add>

- `pattern_stack/{layer}/{component}/file.py` - What it will contain

## Implementation Plan

### Phase 1: Foundation
<describe foundational work - base classes, utilities, schemas>

### Phase 2: Core Implementation
<describe main implementation - models, services, core logic>

### Phase 3: Integration
<describe integration with existing components>

### Phase 4: Testing
<describe test implementation strategy>

## Step by Step Tasks
IMPORTANT: Execute every step in order, top to bottom.

### Task 1: <Foundation Task>
- [ ] Specific action
- [ ] Specific action

### Task 2: <Core Implementation Task>
- [ ] Specific action
- [ ] Specific action

### Task 3: <Integration Task>
- [ ] Specific action
- [ ] Specific action

### Task 4: <Testing Task>
- [ ] Write unit tests with 90%+ coverage
- [ ] Write integration tests if cross-layer
- [ ] Add edge case tests

### Task 5: <Validation Task>
- [ ] Run all validation commands (see below)
- [ ] Ensure all gates pass

<continue as needed - be specific and granular>

## Testing Strategy

### Unit Tests
Location: `pattern_stack/__tests__/{layer}/{component}/test_{file}.py`

Tests needed:
- <list specific test cases>

### Integration Tests
<if feature crosses layers or has external dependencies>

Location: `pattern_stack/__tests__/integration/test_{feature}.py`

Tests needed:
- <list integration scenarios>

### Edge Cases
<list edge cases that must be tested>

- Edge case 1
- Edge case 2

### Test Coverage
Target: 90%+ coverage for new code

## Acceptance Criteria
<list specific, measurable criteria - all must be met>

- [ ] Criterion 1 (measurable and verifiable)
- [ ] Criterion 2
- [ ] All quality gates pass (format, lint, typecheck, validate, test-ci)
- [ ] Test coverage ≥ 90%
- [ ] Architecture validation passes (no layer violations)

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

**IMPORTANT**: Reference `.claude/config/project-config.md` for current validation commands.

```bash
# Code Quality Gates (Sequential)
make format                 # Auto-fix formatting
make lint                   # Check code quality
make typecheck             # Strict type checking
make validate              # Architecture validation

# Testing
make test-ci               # Full test suite (as CI runs it)

# Combined (all gates)
make ci                    # Run all quality checks + tests
```

**Success Criteria**: All commands must execute without errors.

## Notes
<additional notes, future considerations, or context>

### Dependencies Added
<if new packages needed, list them with rationale>

- `package-name` - Why needed

### Future Enhancements
<optional improvements for later>

### References
<links to relevant documentation, patterns, or examples>
```

## Feature
Extract the feature details from the `issue_json` variable (parse the JSON and use the title and body fields).

## Report

- IMPORTANT: Return exclusively the path to the plan file created and nothing else.
- Format: `specs/issue-{issue_number}-{description}.md`
