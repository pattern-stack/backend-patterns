# Agent Orchestration Patterns

Patterns for coordinating multiple specialized agents in a software development workflow, enabling efficient parallel work while maintaining quality and consistency.

## Orchestration Architecture

```
┌─────────────────┐
│    Architect    │  ← Human (You) + AI (Claude) partnership
│ (Strategic)     │     Provides vision, makes decisions
└────────┬────────┘
         │
    ┌────┴────┐
    │ Delegate │
    │ & Route  │
    └────┬────┘
         │
┌────────┴────────┬────────────┬───────────┬──────────────┐
│                 │            │           │              │
▼                 ▼            ▼           ▼              ▼
┌──────────┐  ┌──────────┐  ┌─────────┐  ┌──────────┐  ┌────────┐
│Developer │  │Developer │  │ Tester  │  │ Reviewer │  │DevOps  │
│ Agent 1  │  │ Agent 2  │  │  Agent  │  │  Agent   │  │ Agent  │
└────┬─────┘  └────┬─────┘  └────┬────┘  └────┬─────┘  └───┬────┘
     │             │             │            │             │
     └─────────────┴─────────────┴────────────┴─────────────┘
                                 │
                    ┌────────────┴────────────┐
                    │                         │
                    ▼                         ▼
              ┌──────────┐            ┌──────────┐
              │  GitHub  │            │  Linear  │
              │  Agent   │←──────────→│   Agent  │
              └──────────┘            └──────────┘
```

## Agent Specializations

### Architect (Human + AI)
**Role**: Strategic direction and quality control
**Responsibilities**:
- Define feature requirements
- Make architectural decisions
- Review and approve implementations
- Resolve conflicts between agents

### Developer Agents
**Role**: Implementation specialists
**Types**:
- `pattern-stack-developer`: Atomic Architecture implementation
- `frontend-developer`: React/UI implementation
- `api-developer`: REST/GraphQL endpoint creation
- `database-developer`: Schema and migration design

**Handoff Points**:
- IN: Requirements from Architect
- OUT: Implemented code to Tester Agent

### Tester Agent
**Role**: Quality assurance
**Responsibilities**:
- Write comprehensive tests
- Verify implementation meets requirements
- Check edge cases
- Validate performance

**Handoff Points**:
- IN: Implementation from Developer
- OUT: Test results to Reviewer

### Reviewer Agent
**Role**: Code quality gatekeeper
**Responsibilities**:
- Verify code follows patterns
- Check for security issues
- Ensure documentation completeness
- Validate architectural compliance

**Handoff Points**:
- IN: Tested code from Tester
- OUT: Approved code to GitHub Agent

### GitHub Agent
**Role**: Version control manager
**Responsibilities**:
- Create atomic commits
- Manage branches
- Create pull requests
- Coordinate merges

**Coordination**:
- Notifies Linear Agent of all actions
- Receives commit instructions from Reviewer

### Linear Agent
**Role**: Project tracker
**Responsibilities**:
- Update issue states
- Add progress comments
- Track blockers
- Generate reports

**Coordination**:
- Receives updates from all agents
- Provides status to Architect

## Orchestration Patterns

### Pattern 1: Sequential Development
**When**: Single feature with dependencies

```
Architect → Developer → Tester → Reviewer → GitHub → Linear
```

Example:
```
You: "Implement user authentication"
Claude: Orchestrates sequential flow:
1. Developer implements auth module
2. Tester writes auth tests
3. Reviewer checks security
4. GitHub commits changes
5. Linear updates tickets
```

### Pattern 2: Parallel Development
**When**: Multiple independent features

```
Architect → ├─ Developer1 → Tester1 → ─┐
            ├─ Developer2 → Tester2 → ─┼─ Reviewer → GitHub → Linear
            └─ Developer3 → Tester3 → ─┘
```

Example:
```
You: "Implement user, podcast, and transcript models"
Claude: Orchestrates parallel flow:
1. Three developers work simultaneously
2. Each has dedicated tester
3. Single reviewer consolidates
4. GitHub creates atomic commits for each
5. Linear tracks all three features
```

### Pattern 3: Iterative Refinement
**When**: Complex feature needing iteration

```
Architect → Developer ←→ Tester
              ↓           ↑
            Reviewer ─────┘
              ↓
          GitHub → Linear
```

Example:
```
You: "Optimize transcription performance"
Claude: Orchestrates iterative flow:
1. Developer implements optimization
2. Tester benchmarks performance
3. If not meeting goals, loop back
4. Reviewer approves when goals met
5. GitHub commits final version
```

## Communication Protocols

### Structured Handoffs
Each agent provides structured output for the next:

**Developer → Tester**
```json
{
  "implemented_features": ["user_login", "token_refresh"],
  "files_changed": ["auth.py", "models.py"],
  "test_requirements": ["Test token expiry", "Test concurrent login"],
  "known_limitations": ["Rate limiting not implemented"]
}
```

**Tester → Reviewer**
```json
{
  "test_coverage": "92%",
  "passing_tests": 45,
  "failing_tests": 0,
  "edge_cases_tested": ["null input", "expired token", "malformed data"],
  "performance_results": {"login": "45ms", "refresh": "12ms"}
}
```

### Status Updates
Agents provide regular status updates:

```
Developer Agent: "Completed user model, starting on schema - 40% complete"
Tester Agent: "Found edge case in password validation, creating test"
Reviewer Agent: "Code approved, minor documentation suggestions"
```

## Conflict Resolution

### Resource Conflicts
When agents need the same file:
1. GitHub Agent maintains lock registry
2. Agents request locks before editing
3. Queue forms for contested resources
4. Architect can override if needed

### Opinion Conflicts
When agents disagree:
1. Each agent documents their position
2. Escalate to Architect for decision
3. Decision is documented for future reference
4. Pattern is updated if needed

## Delegation Strategies

### Task Decomposition
Breaking large tasks into agent-sized pieces:

```
Epic: "Implement podcast editing"
  ├─ Developer1: "Create cut model and schema"
  ├─ Developer2: "Implement audio processing"
  ├─ Developer3: "Create editing UI components"
  └─ DevOps: "Set up media processing pipeline"
```

### Skill Matching
Assigning tasks based on agent expertise:

- Complex algorithms → Senior Developer Agent
- UI components → Frontend Developer Agent
- Database design → Database Developer Agent
- CI/CD setup → DevOps Agent

## Quality Gates

### Development Gate
- [ ] Code follows architecture patterns
- [ ] Implementation matches requirements
- [ ] No obvious bugs or errors

### Testing Gate
- [ ] Unit tests pass
- [ ] Integration tests pass
- [ ] Edge cases covered
- [ ] Performance acceptable

### Review Gate
- [ ] Code style consistent
- [ ] Documentation complete
- [ ] Security considered
- [ ] Architecture compliance

### Deployment Gate
- [ ] All tests green
- [ ] Linear tickets updated
- [ ] PR description complete
- [ ] Merge conflicts resolved

## Monitoring and Metrics

### Agent Performance
Track for each agent:
- Tasks completed
- Time per task
- Quality scores
- Rework required

### Orchestration Health
Monitor overall system:
- Bottlenecks (agents waiting)
- Throughput (features/day)
- Quality (bugs escaped)
- Velocity trends

## Anti-Patterns to Avoid

### ❌ Agent Overload
Don't assign too much to one agent while others idle

### ❌ Skipping Gates
Don't bypass quality checks for speed

### ❌ Poor Handoffs
Don't allow vague or incomplete information transfer

### ❌ Architect Micromanagement
Don't override agents unnecessarily

### ❌ Communication Breakdown
Don't allow agents to work in isolation

## Implementation Commands

### Start Orchestrated Task
```
/orchestrate "Implement user profile feature"
→ Analyzes task
→ Decomposes into agent tasks
→ Assigns to appropriate agents
→ Monitors progress
```

### Check Orchestration Status
```
/orchestration-status
→ Shows each agent's current task
→ Displays bottlenecks
→ Reports overall progress
```

### Rebalance Work
```
/rebalance-agents
→ Identifies idle agents
→ Redistributes tasks
→ Optimizes throughput
```

## Success Patterns

### Clear Requirements
Architect provides unambiguous requirements with examples

### Proper Sizing
Tasks are 2-4 hours of agent work maximum

### Continuous Communication
Agents report progress and blockers immediately

### Fail Fast
Problems escalate quickly to Architect

### Learn and Adapt
Patterns updated based on experience

Remember: Orchestration is about coordination, not control. Trust agents to be experts in their domains while ensuring they work together effectively.
