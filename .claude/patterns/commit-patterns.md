# Commit Patterns

Concrete patterns and examples for creating atomic, meaningful commits that tell the story of our codebase evolution.

## Commit Granularity Levels

### Level 1: Single File Changes
**When to use**: New files, isolated refactors, single-file bug fixes

```bash
# New file creation
feat(atoms/storage): Add S3 upload utility (PTS-10)

# Single file refactor
refactor(features/users): Extract email validation logic (PTS-11)

# Isolated bug fix
fix(api/pagination): Correct off-by-one error in offset (PTS-12)
```

### Level 2: Tightly Coupled Changes
**When to use**: Model + schema, implementation + test, closely related files

```bash
# Model and its schemas
feat(features/podcast): Add Podcast model and schemas (PTS-13)

# Implementation with its test
test(features/podcast): Add comprehensive Podcast tests (PTS-13)

# API endpoint and its dependencies
feat(api/podcasts): Add podcast CRUD endpoints (PTS-14)
```

### Level 3: Feature Slices
**When to use**: Complete vertical slice, related infrastructure, multi-file refactor

```bash
# Complete feature implementation
feat(podcast): Implement complete podcast management (PTS-15)

# Infrastructure setup
chore(docker): Add Docker CI environment configuration (PTS-6)

# Cross-cutting refactor
refactor(tests): Reorganize test fixtures for clarity (PTS-16)
```

## Commit Message Templates

### Feature Implementation
```
feat(<layer>/<component>): <Add specific capability> (<ticket>)

<Explain why this feature is needed and any important decisions>

- <Specific change 1>
- <Specific change 2>
```

Example:
```
feat(features/transcript): Add word-level timestamp extraction (BACK-127)

Enables precise editing by tracking exact word boundaries in audio.
Uses WhisperX for improved timestamp accuracy over base Whisper.

- Add WordTimestamp model for storing word boundaries
- Integrate WhisperX alignment algorithm
- Include confidence scores for each word
```

### Bug Fixes
```
fix(<layer>/<component>): <Correct specific issue> (<ticket>)

<Explain what was broken and why this fixes it>

Fixes: <issue reference if applicable>
```

Example:
```
fix(atoms/database): Prevent connection pool exhaustion (BACK-128)

Async sessions were not properly closing connections, leading to
pool exhaustion under load. Now ensures proper cleanup in finally blocks.

Fixes: Connection timeout errors in production
```

### Refactoring
```
refactor(<layer>/<component>): <Improve specific aspect> (<ticket>)

<Explain why this refactor improves the code>

No functional changes.
```

Example:
```
refactor(features/users): Simplify user validation logic (BACK-129)

Consolidates scattered validation into a single UserValidator class.
Improves testability and reduces code duplication.

No functional changes.
```

### Testing
```
test(<layer>/<component>): <Add tests for specific behavior> (<ticket>)

<Explain what edge cases or scenarios are now covered>

Coverage: X% → Y%
```

Example:
```
test(molecules/auth): Add JWT refresh token edge cases (BACK-130)

Ensures proper handling of expired, malformed, and revoked tokens.
Adds tests for concurrent refresh attempts.

Coverage: 78% → 92%
```

## Multi-Commit Sequences

### New Feature Sequence
```bash
# 1. Create the foundation
feat(features/episodes): Add Episode model (BACK-200)

# 2. Add data schemas  
feat(features/episodes): Add Episode input/output schemas (BACK-200)

# 3. Implement core logic
feat(features/episodes): Add Episode domain object (BACK-200)

# 4. Add tests
test(features/episodes): Add Episode domain tests (BACK-200)

# 5. Wire to API
feat(api/episodes): Add Episode CRUD endpoints (BACK-200)

# 6. Integration tests
test(api/episodes): Add Episode API integration tests (BACK-200)
```

### Refactoring Sequence
```bash
# 1. Add tests for existing behavior
test(features/users): Add tests for current user service (BACK-201)

# 2. Extract interface
refactor(features/users): Extract UserService interface (BACK-201)

# 3. Refactor implementation
refactor(features/users): Simplify UserService implementation (BACK-201)

# 4. Update consumers
refactor(api/users): Update to use new UserService interface (BACK-201)
```

### Bug Fix Sequence
```bash
# 1. Add failing test
test(features/auth): Add test reproducing login race condition (BACK-202)

# 2. Fix the issue
fix(features/auth): Prevent race condition in token generation (BACK-202)

# 3. Add prevention tests
test(features/auth): Add guards against future race conditions (BACK-202)
```

## Commit Message Anti-Patterns

### ❌ Too Vague
```bash
fix: Fix stuff
feat: Update code
refactor: Changes
```

### ❌ Too Broad
```bash
feat: Implement entire podcast system with storage, transcription, and API
```

### ❌ Missing Context
```bash
fix: Fix bug  # Which bug? Why was it broken?
```

### ❌ Wrong Type
```bash
feat: Fix pagination  # Should be 'fix'
fix: Add new endpoint  # Should be 'feat'
```

### ❌ No Ticket Reference
```bash
feat(api): Add user endpoints  # Missing (BACK-XXX)
```

## Special Commit Types

### Breaking Changes
```
feat(api)!: Change podcast ID from UUID to string (BACK-203)

BREAKING CHANGE: Podcast IDs are now string-based instead of UUIDs.
Clients must update ID handling logic.

Migration guide: docs/migrations/podcast-id-change.md
```

### Reverts
```
revert: feat(api): Add experimental caching (BACK-204)

This reverts commit abc123def.

Caching implementation caused memory leaks in production.
Will revisit with better implementation.
```

### Hotfixes
```
hotfix(api): Block malformed requests causing crashes (BACK-205)

Emergency fix to prevent server crashes from malformed JSON.
Adds validation before parsing request body.

Deployed directly to production.
```

## Commit Verification Checklist

Before creating any commit:
- [ ] Changes are focused on one concern
- [ ] Commit type matches the change (feat/fix/refactor/etc)
- [ ] Scope accurately reflects affected components
- [ ] Message explains "why" not just "what"
- [ ] Linear ticket is referenced
- [ ] Code builds successfully
- [ ] Tests pass
- [ ] No unintended files included

## Working with Agents

When instructing agents about commits:

### For Developer Agents
```
"Implement the feature with these commits:
1. Create model file - feat(features/X): Add X model
2. Add schemas - feat(features/X): Add X schemas  
3. Implement logic - feat(features/X): Add X domain object
4. Add tests - test(features/X): Add X tests"
```

### For GitHub Agent
```
"Review changes and create atomic commits following commit-patterns.md.
Each commit should build and pass tests independently."
```

### For Review Agents
```
"Verify each commit follows patterns:
- Atomic changes
- Proper type and scope
- Clear message with ticket
- Builds successfully"
```

## Git Commands for Atomic Commits

### Stage Specific Files
```bash
git add path/to/specific/file.py
git commit -m "feat(scope): Specific change (BACK-123)"
```

### Interactive Staging
```bash
git add -p  # Stage chunks interactively
```

### Amend Last Commit
```bash
git commit --amend  # Fix the last commit
```

### Split a Commit
```bash
git reset HEAD~1  # Undo last commit, keep changes
# Now create multiple smaller commits
```

Remember: Each commit should improve the codebase and be understandable in isolation.