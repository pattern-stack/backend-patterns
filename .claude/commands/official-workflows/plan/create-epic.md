# Epic Creation Workflow

Use this command to create well-structured epics in Linear.

## Quick Start
```
/create-epic
```

## Epic Structure

### Parent Team Epic (Strategic)
```markdown
Title: [Feature] - [High-level Description]
Team: PodcastPartner (PP)
Type: Epic

## Business Value
[Why are we building this? What problem does it solve?]

## Success Metrics
- [ ] [Measurable outcome]
- [ ] [Measurable outcome]
- [ ] [Measurable outcome]

## Scope
### Included
- [What's in scope]
- [What's in scope]

### Excluded  
- [What's NOT in scope]
- [What's NOT in scope]

## Timeline
- Start: [Date]
- Target: [Duration]
- Milestones:
  - [ ] Week 1: [Milestone]
  - [ ] Week 2: [Milestone]

## Team Breakdown
- BACK: [Backend work description]
- FRONT: [Frontend work description]
- INFRA: [Infrastructure work description]

## Dependencies
- Requires: [What must exist first]
- Enables: [What this unblocks]

## Risks
- [Risk]: [Mitigation strategy]
- [Risk]: [Mitigation strategy]
```

### Subteam Epic (Implementation)
```markdown
Title: [Team] - [Phase/Feature Name]
Team: Backend (BACK) / Frontend (FRONT) / Infrastructure (INFRA)
Parent: PP-[X]
Type: Epic

## Overview
[Technical description of what we're building]

## Deliverables
- [ ] [Specific deliverable]
- [ ] [Specific deliverable]
- [ ] [Specific deliverable]

## Architecture
- **Components**: [What needs to be built]
- **Patterns**: [Which patterns to follow]
- **Integration Points**: [How it connects]

## Phase Breakdown
### Phase 1: [Name] ([X] tickets)
- BACK-[X]: [Ticket title]
- BACK-[X]: [Ticket title]

### Phase 2: [Name] ([X] tickets)
- BACK-[X]: [Ticket title]
- BACK-[X]: [Ticket title]

## Technical Decisions
- [Decision]: [Rationale]
- [Decision]: [Rationale]

## Definition of Done
- [ ] All tickets completed
- [ ] Tests passing with >80% coverage
- [ ] Documentation updated
- [ ] Deployed to staging
- [ ] Stakeholder approval
```

## Epic Types

### 1. Feature Epic
For new functionality
```
Example: PP-1 - Core Podcast Editing Platform
Breakdown: Upload → Process → Edit → Export
```

### 2. Technical Epic
For infrastructure/architecture work
```
Example: PP-10 - Implement Async Processing Queue
Breakdown: Queue setup → Worker pool → Monitoring
```

### 3. Integration Epic
For cross-team work
```
Example: PP-20 - Frontend-Backend API Integration
Breakdown: Contract definition → Implementation → Testing
```

### 4. Migration Epic
For system changes
```
Example: PP-30 - Migrate to WhisperX
Breakdown: Research → Prototype → Migrate → Validate
```

## Interactive Creation Process

When you run `/create-epic`, I will:

1. **Determine Epic Type**
   ```
   What type of epic are you creating?
   1. Feature - New user-facing functionality
   2. Technical - Infrastructure/architecture
   3. Integration - Cross-team coordination
   4. Migration - System changes
   ```

2. **Gather Information**
   ```
   Epic title: [Your input]
   Business value: [Your input]
   Target timeline: [Your input]
   Teams involved: [BACK/FRONT/INFRA]
   ```

3. **Generate Structure**
   - Create parent epic if needed
   - Create subteam epics
   - Link relationships
   - Set up phases

4. **Review & Refine**
   ```
   Here's your epic structure:
   [Shows full epic]
   
   Actions: (edit/approve/regenerate)
   ```

## Best Practices

### DO:
- ✅ Start with business value
- ✅ Define clear success metrics
- ✅ Break into 2-week phases max
- ✅ Identify risks early
- ✅ Set realistic timelines

### DON'T:
- ❌ Create epics without clear outcomes
- ❌ Mix multiple features in one epic
- ❌ Forget cross-team dependencies
- ❌ Underestimate complexity

## Epic Estimation

### T-Shirt Sizing
- **S**: 1-2 weeks (5-10 tickets)
- **M**: 2-4 weeks (10-20 tickets)
- **L**: 4-8 weeks (20-40 tickets)
- **XL**: 8+ weeks (consider breaking up)

### Complexity Factors
- Number of teams involved
- External dependencies
- Technical unknowns
- Integration requirements

## Examples

### Example 1: Transcription Feature
```
PP-1: Automated Podcast Transcription
├── BACK-1: Transcription Pipeline (M)
│   ├── Phase 1: Whisper Integration (5 tickets)
│   ├── Phase 2: Problem Detection (4 tickets)
│   └── Phase 3: Storage & Retrieval (3 tickets)
└── FRONT-1: Transcript Viewer (S)
    ├── Phase 1: Basic Display (3 tickets)
    └── Phase 2: Interactive Editing (4 tickets)
```

### Example 2: Infrastructure Setup
```
PP-5: Production Infrastructure
└── INFRA-1: AWS Deployment Pipeline (L)
    ├── Phase 1: Terraform Setup (6 tickets)
    ├── Phase 2: Container Orchestration (5 tickets)
    ├── Phase 3: Monitoring & Alerts (4 tickets)
    └── Phase 4: CI/CD Integration (5 tickets)
```

## Ready to Create?

Type `/create-epic` to start the interactive epic creation process!