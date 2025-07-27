# Sprint Planning Workflow

Use this command to plan sprints effectively across multiple teams.

## Quick Start
```
/plan-sprint
```

## Sprint Structure

### Sprint Overview
```markdown
Sprint: [Number] - [Theme/Focus]
Duration: 2 weeks
Teams: BACK, FRONT, INFRA

## Sprint Goal
[One sentence describing what we'll accomplish]

## Team Commitments
- BACK: [X] points - [Focus area]
- FRONT: [X] points - [Focus area]  
- INFRA: [X] points - [Focus area]

## Key Deliverables
- [ ] [Major deliverable]
- [ ] [Major deliverable]
- [ ] [Major deliverable]

## Dependencies & Risks
- [Dependency]: [Mitigation plan]
- [Risk]: [Mitigation plan]
```

## Sprint Planning Process

### 1. Review Previous Sprint
```
Previous Sprint Velocity:
- BACK: Planned 21, Completed 18
- FRONT: Planned 13, Completed 13
- INFRA: Planned 8, Completed 10

Carryover Items:
- BACK-45: Transcript storage (3 points)
- FRONT-12: Upload UI polish (2 points)
```

### 2. Capacity Planning
```
Team Capacity (points):
- BACK: 20 (1 dev × 10 days × 2 points/day)
- FRONT: 15 (1 dev × 10 days × 1.5 points/day)
- INFRA: 10 (0.5 dev × 10 days × 2 points/day)

Adjustments:
- Holidays: -X points
- Meetings: -X points
- Support: -X points
```

### 3. Backlog Prioritization
```
Priority Matrix:
┌─────────────┬─────────────┐
│ High Value  │ High Value  │
│ Low Effort  │ High Effort │
│ (DO FIRST)  │ (PLAN)      │
├─────────────┼─────────────┤
│ Low Value   │ Low Value   │
│ Low Effort  │ High Effort │
│ (MAYBE)     │ (AVOID)     │
└─────────────┴─────────────┘
```

### 4. Sprint Backlog Selection

#### Selection Criteria
1. **Dependencies First**: Unblock other teams
2. **User Value**: Features users will see
3. **Technical Debt**: 20% allocation
4. **Bug Fixes**: Based on severity

#### Team Backlogs

**Backend Sprint Backlog**
```
Must Have (60%):
- BACK-31: Upload endpoint (5 pts)
- BACK-32: Transcription job (8 pts)

Should Have (30%):
- BACK-33: Progress tracking (3 pts)
- BACK-34: Error handling (2 pts)

Could Have (10%):
- BACK-35: Performance optimization (2 pts)
```

## Interactive Sprint Planning

When you run `/plan-sprint`, I will:

1. **Review Current State**
   ```
   Current Sprint: Sprint 3
   Days Remaining: 3
   Completion Rate: 72%
   
   Start planning Sprint 4? (yes/review-current)
   ```

2. **Set Sprint Parameters**
   ```
   Sprint Number: 4
   Start Date: [Date]
   End Date: [Date + 2 weeks]
   Theme/Focus: [e.g., "Transcription Pipeline"]
   ```

3. **Calculate Capacity**
   ```
   Team Member Availability:
   - Backend Dev 1: 100% (20 points)
   - Frontend Dev 1: 80% (12 points)
   - DevOps: 50% (10 points)
   
   Total Capacity: 42 points
   ```

4. **Select Backlog Items**
   ```
   Available Items (sorted by priority):
   
   1. BACK-31: Upload endpoint [5 pts] ⚡ Blocks FRONT-15
   2. BACK-32: Transcription job [8 pts] 
   3. FRONT-15: Upload UI [5 pts] ⏳ Blocked by BACK-31
   4. INFRA-20: Redis setup [3 pts]
   
   Add to sprint? (1,2,3.../done)
   ```

5. **Balance Workload**
   ```
   Current Sprint Load:
   - BACK: 18/20 points (90%)
   - FRONT: 10/12 points (83%)
   - INFRA: 8/10 points (80%)
   
   Balanced? (yes/adjust)
   ```

## Sprint Patterns

### Pattern 1: Vertical Slice Sprint
Focus on delivering complete features
```
Sprint Goal: Complete upload-to-transcript flow
- BACK: Upload API + Transcription
- FRONT: Upload UI + Progress display
- INFRA: Queue setup + Monitoring
```

### Pattern 2: Foundation Sprint
Build infrastructure for future work
```
Sprint Goal: Set up core infrastructure
- BACK: Database models + Base API
- FRONT: Component library + Auth
- INFRA: CI/CD + Environments
```

### Pattern 3: Polish Sprint
Improve existing features
```
Sprint Goal: Improve reliability and UX
- BACK: Error handling + Performance
- FRONT: Loading states + Animations
- INFRA: Monitoring + Alerts
```

## Daily Standup Support

### Standup Template
```
Team: [BACK/FRONT/INFRA]
Date: [Date]

Yesterday:
- ✅ Completed BACK-31 (Upload endpoint)
- 🔄 Progress on BACK-32 (50% done)

Today:
- Continue BACK-32 (Transcription job)
- Start BACK-33 if time permits

Blockers:
- ⚠️ Waiting for INFRA-20 (Redis) to test caching

Sprint Progress: 8/20 points (40%)
```

### Burndown Tracking
```
Sprint 4 Burndown:
Day 1:  ████████████████████ 42 pts
Day 2:  ██████████████████░░ 38 pts
Day 3:  ████████████████░░░░ 34 pts
Day 4:  ██████████████░░░░░░ 30 pts
Day 5:  ████████████░░░░░░░░ 25 pts
...
Day 10: ██░░░░░░░░░░░░░░░░░░ 5 pts

On Track: ✅ Yes
```

## Sprint Metrics

### Velocity Tracking
```
Historical Velocity:
Sprint 1: BACK-18, FRONT-12, INFRA-8  = 38 total
Sprint 2: BACK-20, FRONT-13, INFRA-10 = 43 total  
Sprint 3: BACK-19, FRONT-15, INFRA-9  = 43 total
Average: 41 points/sprint
```

### Quality Metrics
```
Sprint Quality Score:
- Planned vs Completed: 90%
- Bug Escape Rate: 5%
- Test Coverage Delta: +3%
- Technical Debt Ratio: 18%
```

## Sprint Ceremonies

### 1. Sprint Planning (Day 1)
- Review backlog (1 hour)
- Estimate items (1 hour)
- Commit to sprint (30 min)

### 2. Daily Standups
- 15 minutes max
- Focus on blockers
- Update Linear boards

### 3. Sprint Review (Day 10)
- Demo completed work
- Gather feedback
- Update documentation

### 4. Sprint Retrospective
- What went well?
- What could improve?
- Action items for next sprint

## Common Issues & Solutions

### Issue: Overcommitment
**Symptom**: Consistently missing sprint goals
**Solution**: Reduce capacity to 80% of theoretical max

### Issue: Cross-team Dependencies
**Symptom**: Teams blocked waiting for others
**Solution**: Prioritize dependency work first

### Issue: Scope Creep
**Symptom**: New work added mid-sprint
**Solution**: Strict sprint lock after planning

## Ready to Plan?

Type `/plan-sprint` to start interactive sprint planning!