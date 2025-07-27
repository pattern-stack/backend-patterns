# Ticket Refinement Kickoff Command

Use this command to start a ticket refinement session for PodPal.

## Quick Start

To begin ticket refinement, just say:
```
/refine-tickets
```

## What This Command Does

1. **Reviews Current State**
   - Checks implementation plan in `specs/implementation-plan-mvp.md`
   - Reviews existing tickets if any
   - Identifies what phase we're planning

2. **Creates Ticket Structure**
   - Parent epic in PP team
   - Phase-based epics in BACK team
   - Individual feature tickets
   - Proper dependencies

3. **Follows Our Patterns**
   - Uses templates from `.claude/commands/workflows/templates/`
   - Applies naming conventions
   - Sets appropriate estimates
   - Links dependencies

## Refinement Process

### Phase 1: Foundation Tickets
```yaml
Epic: BACK-1 - Phase 1: Foundation & Setup
Tickets:
  - BACK-2: Project setup with pattern-stack
  - BACK-3: Implement core data models
  - BACK-4: Create storage atoms (S3/MinIO)
  - BACK-5: Create media atoms (FFmpeg)
  - BACK-6: Create transcription atoms (Whisper)
  - BACK-7: Basic API structure
```

### Phase 2: Transcription Pipeline
```yaml
Epic: BACK-10 - Phase 2: Transcription Pipeline
Tickets:
  - BACK-11: Whisper model integration
  - BACK-12: Word-level timestamp extraction
  - BACK-13: Problem detection (fillers, pauses)
  - BACK-14: Audio sync implementation
  - BACK-15: Transcript storage optimization
```

### Phase 3: Editing Engine
```yaml
Epic: BACK-20 - Phase 3: Editing Engine  
Tickets:
  - BACK-21: Cut model implementation
  - BACK-22: FFmpeg cut processing
  - BACK-23: Export pipeline
  - BACK-24: Undo/redo system
  - BACK-25: Progress tracking
```

### Phase 4: API & Interface
```yaml
Epic: BACK-30 - Phase 4: API & Basic UI
Tickets:
  - BACK-31: Podcast CRUD endpoints
  - BACK-32: Transcript endpoints
  - BACK-33: Edit operation endpoints
  - BACK-34: WebSocket for real-time updates
  - BACK-35: Basic upload interface
```

## Ticket Template

Each ticket will follow this structure:

```markdown
## Overview
[What we're building and why - 1 paragraph]

## Context
- **Epic**: [Parent epic]
- **Phase**: [Which implementation phase]
- **Dependencies**: [What must be done first]

## Architecture
- **Layer**: [atoms/features/molecules/organisms]
- **Pattern**: [Which pattern to follow]
- **Reference**: [Existing code to model after]

## Requirements
1. [Specific requirement]
2. [Specific requirement]
3. [Specific requirement]

## Acceptance Criteria
- [ ] Follows [specific] pattern from architecture
- [ ] Includes comprehensive error handling
- [ ] Has >80% test coverage
- [ ] Documented with docstrings
- [ ] Integrates with [specific system]

## Technical Notes
[Any helpful context, gotchas, or considerations]

## Estimate
[1-3 days]
```

## Review Checklist

Before creating tickets, ensure:
- [ ] No code snippets in tickets
- [ ] Clear architectural guidance
- [ ] Proper layer assignment
- [ ] Dependencies identified
- [ ] 1-3 day scope
- [ ] Acceptance criteria measurable

## Interactive Mode

When you run `/refine-tickets`, I will:

1. **Show Current Plan**
   - Display phase breakdown
   - Show feature groupings

2. **Create Tickets Interactively**
   - Start with Phase 1
   - Create each ticket with your input
   - Set up proper dependencies

3. **Review Before Finalizing**
   - Show all tickets
   - Allow edits
   - Confirm structure

## Example Session

```
You: /refine-tickets

Claude: Starting ticket refinement for PodPal MVP...

Current plan has 4 phases:
- Phase 1: Foundation (6 tickets)
- Phase 2: Transcription (5 tickets)  
- Phase 3: Editing (5 tickets)
- Phase 4: API & UI (5 tickets)

Let's start with Phase 1. First ticket:

**BACK-2: Project setup with pattern-stack**

Overview: Initialize PodPal backend with pattern-stack dependency...
[Shows full ticket]

Does this look good? (yes/edit/skip)
```

## Tips for Good Refinement

1. **Keep It Flexible**: Don't over-specify implementation
2. **Think Dependencies**: What needs to exist first?
3. **Vertical Slices**: Each ticket should produce working code
4. **Test Early**: Include testing in acceptance criteria
5. **Document Why**: Context is crucial for future devs

## Ready to Start?

Just say `/refine-tickets` and we'll begin creating well-structured Linear tickets for the PodPal MVP!