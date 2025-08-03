# Claude Development Patterns & Principles

This directory contains the core patterns, principles, and workflows that guide our development process. These patterns ensure consistency, quality, and efficient collaboration between human architects and AI agents.

## Directory Structure

```
.claude/patterns/
├── README.md                    # This file - overview and index
├── core-principles.md           # Fundamental principles that guide all work
├── commit-patterns.md           # Atomic commit standards and examples
├── agent-orchestration.md       # How agents work together
├── code-review-patterns.md      # Review standards and checklists
├── testing-patterns.md          # TDD and testing strategies
└── architecture-patterns.md     # Atomic Architecture guidelines
```

## Quick Reference

### 🎯 Core Principles
- **Small, Atomic Changes**: Every commit does one thing well
- **Continuous Integration**: Every commit must build and pass tests
- **Clear Communication**: Commit messages and PRs tell the story
- **Agent Orchestration**: Specialized agents for specialized tasks
- **Human-in-the-Loop**: Architects guide, agents implement

### 📝 Key Patterns

1. **Atomic Commit Workflow** (`/atomic-commit-workflow`)
   - File-level commits for clarity
   - Each commit maintains working state
   - Proper Linear ticket references

2. **Agent Orchestration** 
   - Developer agents → Tester agents → Reviewer agents
   - GitHub agent manages version control
   - Linear agent tracks progress throughout

3. **TDD Workflow**
   - Write test first
   - Implement minimal solution
   - Refactor with confidence

4. **Architecture Enforcement**
   - Atoms → Features → Molecules → Organisms
   - No reverse dependencies
   - Clear separation of concerns

## Usage

These patterns are:
- **Living Documents**: Update as we learn and improve
- **Agent Instructions**: Agents reference these for guidance
- **Team Standards**: Ensure consistency across all work
- **Quality Gates**: Define what "done" means

## Getting Started

1. Read `core-principles.md` first
2. Review relevant patterns for your current task
3. Reference patterns in agent instructions
4. Update patterns based on learnings

## Pattern Template

When adding new patterns, use this structure:

```markdown
# [Pattern Name]

## Context
When and why to use this pattern

## Problem
What problem does this solve?

## Solution
How to implement the pattern

## Examples
Concrete examples of the pattern in use

## Anti-patterns
What to avoid

## References
Related patterns and documentation
```