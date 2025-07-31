# Atomic Commit Workflow

This workflow establishes our team orchestration pattern with small, focused commits for better code review and git history.

## Philosophy

We follow an "atomic commit" approach where:
- Each commit represents ONE logical change
- Commits are small enough to review in isolation
- Each commit maintains a working state (builds and tests pass)
- Related changes are grouped but still atomic

## Workflow Pattern

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│  Architect  │────▶│  Developers  │────▶│   Testers   │────▶│  Reviewers   │
│  (You & I)  │     │   (Agents)   │     │  (Agents)   │     │   (Agents)   │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘
       │                                                               │
       │            ┌──────────────┐     ┌──────────────┐            │
       └───────────▶│    GitHub    │────▶│    Linear    │◀───────────┘
                    │   (Agent)    │     │     (PM)     │
                    └──────────────┘     └──────────────┘
```

## Commit Granularity Guidelines

### Level 1: File-Level Commits
Best for:
- New file creation
- Single-file refactoring
- Isolated bug fixes

Example:
```
feat(auth): Add JWT token validation utility
fix(api): Correct pagination offset calculation
```

### Level 2: Feature-Slice Commits
Best for:
- Related changes across 2-3 files
- Model + Schema updates
- Test + Implementation pairs

Example:
```
feat(users): Add user profile model and schemas
test(users): Add comprehensive user service tests
```

### Level 3: Component Commits
Best for:
- Complete feature implementation
- Multi-file refactoring
- Infrastructure changes

Example:
```
feat(podcast): Implement complete podcast domain object
refactor(tests): Reorganize test structure for clarity
```

## Implementation Steps

When starting work on any task:

### 1. Planning Phase
```
You: "Let's implement [feature]"
Me: "I'll use the atomic-commit-workflow to break this down:
     - Component A: 3 commits
     - Component B: 2 commits  
     - Tests: 2 commits
     - Documentation: 1 commit"
```

### 2. Development Phase
For each logical unit:
1. Implement the change
2. Run relevant tests
3. Create focused commit
4. Update Linear via PM agent
5. Continue to next unit

### 3. Integration Phase
After all commits:
1. Review commit history
2. Ensure Linear tickets updated
3. Create comprehensive PR
4. Link all related issues

## Commit Message Standards

### Format
```
<type>(<scope>): <subject> (<ticket>)

[optional body]

[optional footer]
```

### Types
- `feat`: New feature
- `fix`: Bug fix
- `refactor`: Code change that neither fixes a bug nor adds a feature
- `test`: Adding missing tests
- `docs`: Documentation only changes
- `style`: Formatting, missing semi-colons, etc
- `perf`: Performance improvements
- `chore`: Maintenance tasks
- `build`: Changes to build system

### Scope
Use the most specific scope:
- Architecture layers: `atoms`, `features`, `molecules`, `organisms`
- Components: `auth`, `users`, `api`, `database`
- Infrastructure: `ci`, `docker`, `deps`

### Examples
```
feat(atoms/storage): Add S3 upload utility (BACK-123)
fix(features/users): Correct email validation regex (BACK-124)
test(molecules/auth): Add JWT refresh token tests (BACK-125)
refactor(organisms/api): Simplify error handling (BACK-126)
```

## Working with Agents

### Developer Agents
When delegating to developer agents:
```
"Implement the user profile feature following atomic commits:
 1. Create model file (commit)
 2. Add schemas (commit)
 3. Implement service methods (commit per method)
 4. Add tests (commit per test class)"
```

### GitHub Agent
Instruct the GitHub agent:
```
"Create commits following our atomic workflow:
 - One commit per logical change
 - Ensure each commit builds
 - Reference appropriate Linear tickets"
```

### Linear PM Agent
The PM agent should:
- Update issues after each commit
- Add commit references to issue comments
- Track granular progress

## Benefits

1. **Better Code Review**: Reviewers can understand each change in isolation
2. **Cleaner History**: Easy to bisect, revert, or cherry-pick
3. **Parallel Development**: Multiple agents can work on different commits
4. **Progress Tracking**: Linear shows granular progress
5. **Quality Gates**: Each commit must pass tests

## Anti-Patterns to Avoid

❌ **Monolithic Commits**
```
feat: Implement entire authentication system
```

❌ **Mixed Concerns**
```
feat: Add user API and fix pagination bug and update docs
```

❌ **WIP Commits**
```
WIP: Stuff
```

❌ **Breaking Commits**
```
feat: Add model (tests will be fixed in next commit)
```

## Activation

To activate this workflow for any task:
```
/atomic-commit-workflow [task-description]
```

This will:
1. Analyze the task
2. Break it into atomic commits
3. Create a commit plan
4. Guide implementation
5. Coordinate with all agents

## Commit Plan Template

When planning commits, use this template:
```markdown
## Commit Plan for [Feature/Task]

### Phase 1: Foundation (2 commits)
1. `feat(scope): Create base structure` - Files: X, Y
2. `feat(scope): Add core types` - Files: Z

### Phase 2: Implementation (3 commits)  
1. `feat(scope): Implement method A` - Files: X
2. `feat(scope): Implement method B` - Files: X
3. `test(scope): Add unit tests` - Files: test_X

### Phase 3: Integration (1 commit)
1. `feat(scope): Wire up to API layer` - Files: api/X

Total: 6 atomic commits
```

## Remember

- Every commit should tell a story
- The git log should read like a changelog
- Future developers (including yourself) will thank you
- Small commits = faster reviews = faster shipping