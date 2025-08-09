# Core Development Principles

These principles guide ALL work in this codebase and MUST be followed by every agent and contributor.

## 🌟 Fundamental Principles

### 1. Atomic Everything
- **Commits**: One logical change per commit
- **PRs**: Focused on a single objective
- **Issues**: Small enough to complete in 1-3 days
- **Tests**: One assertion per test method

### 2. Continuous Working State
- Every commit must build successfully
- Every commit must pass existing tests
- Never commit code that breaks functionality
- Fix forward, don't commit broken states

### 3. Clear Communication
- Commit messages explain the "why" not just "what"
- PR descriptions include context and testing notes
- Code comments explain complex logic
- Documentation is updated with code

### 4. Test-Driven Development
- Write the test first
- See it fail
- Write minimal code to pass
- Refactor with confidence
- Never skip the red-green-refactor cycle

### 5. Architecture Integrity
```
Organisms (UI) → Molecules (Orchestration) → Features (Domain) → Atoms (Foundation)
```
- No reverse dependencies
- Each layer has a clear responsibility
- Shared code goes in atoms
- Domain logic stays in features

## 🤝 Agent Collaboration Principles

### 1. Specialized Agents for Specialized Tasks
- GitHub agent handles ONLY git operations
- Linear agent handles ONLY issue tracking
- Developer agents handle ONLY implementation
- Each agent is an expert in their domain

### 2. Clear Handoffs
- Agents communicate through structured data
- State transitions are explicit
- No agent assumes another's responsibility
- Coordination through delegation, not duplication

### 3. Human Architect Guidance
- Humans provide high-level direction
- Agents handle implementation details
- Architects review and guide
- Final decisions remain with humans

## 📊 Quality Standards

### 1. Code Coverage
- Minimum 80% coverage per module
- 100% coverage for critical paths
- Tests are meaningful, not just coverage

### 2. Performance
- Benchmark critical operations
- Set performance budgets
- Monitor for regressions
- Optimize based on data

### 3. Security
- Never commit secrets or keys
- Validate all inputs
- Follow OWASP guidelines
- Regular security reviews

## 🔄 Workflow Principles

### 1. Progressive Elaboration
- Start with the simplest solution
- Add complexity only when needed
- Refactor continuously
- Keep technical debt low

### 2. Fail Fast
- Validate assumptions early
- Run tests frequently
- Get feedback quickly
- Course correct immediately

### 3. Document Decisions
- ADRs for architectural choices
- Comments for complex logic
- README for setup and usage
- CHANGELOG for version history

## 🚀 Commit Message Principles

### Format
```
type(scope): subject (TICKET-ID)

[optional body explaining why]

[optional footer with breaking changes]
```

### Rules
1. Subject line ≤ 50 characters
2. Use imperative mood ("Add" not "Added")
3. Capitalize first letter
4. No period at end
5. Reference Linear ticket always

### Examples
✅ GOOD:
```
feat(auth): Add JWT refresh token support (BACK-123)

Implements token refresh to improve user experience by
eliminating frequent re-authentication requirements.
```

❌ BAD:
```
updated stuff
```

## 🎯 Decision Making

### When in Doubt
1. Choose clarity over cleverness
2. Choose simple over complex
3. Choose explicit over implicit
4. Choose tested over untested
5. Choose documented over undocumented

### Trade-off Priorities
1. **Correctness** - It must work right
2. **Clarity** - It must be understandable
3. **Performance** - It must be fast enough
4. **Features** - It must do enough

## 📋 Review Checklist

Before ANY commit:
- [ ] Code builds successfully
- [ ] Tests pass
- [ ] Commit message follows format
- [ ] Changes are focused
- [ ] Documentation updated if needed

Before ANY PR:
- [ ] All commits are atomic
- [ ] Linear ticket updated
- [ ] Tests added/updated
- [ ] PR description complete
- [ ] Ready for review

## 🔗 Cross-References

All agents MUST reference these principles:
- Pattern Stack Developer: Apply to implementation
- GitHub Operations Manager: Enforce in commits
- Linear Project Manager: Reflect in issue structure
- Test Orchestrator: Validate in test design
- Code Reviewer: Check during reviews

## 💡 Living Document

These principles evolve with our understanding. When you discover a better way:
1. Propose the change
2. Discuss with architects
3. Update this document
4. Inform all agents

Remember: Principles guide us toward excellence, not perfection. When principles conflict, discuss and decide thoughtfully.
