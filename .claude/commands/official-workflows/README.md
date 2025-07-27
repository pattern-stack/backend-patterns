# Official Development Workflows

This directory contains the three-stage development approach for PodPal:

## 📋 Plan Stage (`/plan`)
Planning and ticket creation workflows
- `refine-tickets.md` - Interactive ticket refinement
- `create-epic.md` - Epic creation workflow
- `plan-sprint.md` - Sprint planning workflow
- `estimate-work.md` - Work estimation guidelines

## 💻 Code Stage (`/code`)
Implementation workflows
- `start-feature.md` - Begin feature implementation
- `atomic-development.md` - Follow atomic architecture
- `test-driven.md` - TDD workflow
- `commit-standards.md` - Commit message standards

## 👀 Review Stage (`/review`)
Code review and quality workflows
- `pr-review.md` - Pull request review process
- `architecture-review.md` - Architecture compliance
- `test-coverage.md` - Test coverage verification
- `deploy-checklist.md` - Pre-deployment checklist

## Quick Commands

### Planning Phase
```bash
# Start ticket refinement
/refine-tickets

# Create new epic
/create-epic

# Plan sprint
/plan-sprint
```

### Coding Phase
```bash
# Start new feature
/start-feature BACK-123

# Run TDD workflow
/tdd

# Commit with standards
/commit
```

### Review Phase
```bash
# Review PR
/review-pr

# Check architecture
/check-architecture

# Verify coverage
/check-coverage
```

## Workflow Philosophy

1. **Plan First**: Never code without tickets
2. **Code Clean**: Follow patterns religiously  
3. **Review Thoroughly**: Quality over speed

Each workflow is designed to be:
- Interactive
- Self-documenting
- Reusable across projects
- AI-assistant friendly