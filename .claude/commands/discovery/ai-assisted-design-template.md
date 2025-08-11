# AI-Assisted Design Process Template

## Purpose
This template captures the successful design process used for Pattern Stack framework design, enabling replication for future architectural decisions.

## Process Overview

```mermaid
graph LR
    A[Vague Idea] --> B[Open Exploration]
    B --> C[Generate Options]
    C --> D[Challenge Assumptions]
    D --> E[Refine Design]
    E --> F[Validate with Examples]
    F --> G[Document Decisions]
    G --> H[Create Implementation Plan]
```

## Phase 1: Open Exploration

### Human Role
- Present the vision or problem
- Share constraints and context
- Ask "what if" questions
- Don't over-specify initially

### AI Role
- Generate multiple approaches
- Identify patterns from examples
- Propose initial architectures
- Ask clarifying questions

### Example Prompts
```
"I want to build a framework that..."
"How might we handle..."
"What patterns do you see in..."
"Explore different ways to..."
```

## Phase 2: Challenge and Refine

### Human Role
- Challenge proposals ("This doesn't feel right")
- Provide domain expertise
- Share industry experience
- Identify missing pieces

### AI Role
- Defend or adjust proposals
- Provide alternatives
- Show tradeoffs
- Incorporate feedback

### Effective Challenges
```
"Where does X come from?"
"This seems too complex"
"How does this scale?"
"What about edge case Y?"
```

## Phase 3: Validate with Examples

### Human Role
- Provide real-world scenarios
- Test against actual use cases
- Identify gaps in coverage
- Suggest additional examples

### AI Role
- Apply patterns to examples
- Show how design handles cases
- Identify pattern combinations
- Validate coverage percentage

### Validation Checklist
- [ ] Test with 3+ different domains
- [ ] Include simple and complex cases
- [ ] Try edge cases and exceptions
- [ ] Check multi-pattern scenarios

## Phase 4: Document and Decide

### Human Role
- Make final decisions
- Choose between tradeoffs
- Set priorities
- Approve naming

### AI Role
- Create comprehensive documentation
- Generate ADRs
- Outline implementation steps
- Capture rationale

### Documentation Outputs
1. Design documents with patterns
2. ADR with decisions and rationale
3. Implementation roadmap
4. Example code snippets

## Communication Patterns

### Effective Human Messages

#### Vision Setting
```
"I want X to be Y"
"The goal is to enable Z"
"It should feel like A but work like B"
```

#### Challenging
```
"This doesn't feel right because..."
"I don't understand where X comes from"
"This seems to have influenced the design too much"
```

#### Deciding
```
"Let's go with option A"
"I prefer semantic over generic"
"This is Pattern Stack, baby!" (brand reinforcement)
```

### Effective AI Responses

#### Exploration
```
"Here are three approaches:
1. [Approach with pros/cons]
2. [Approach with pros/cons]
3. [Approach with pros/cons]"
```

#### Pattern Recognition
```
"Looking at these examples, I see 7 patterns:
- Pattern 1: [description] - Examples: [list]
- Pattern 2: [description] - Examples: [list]"
```

#### Validation
```
"Testing against [domain]:
- Entity A maps to Pattern X
- Entity B uses Pattern Y + Z
- Coverage: 90% of entities fit patterns"
```

## Key Success Factors

### 1. Iterative Refinement
- Don't accept first solution
- Each challenge improves design
- Multiple rounds of feedback
- Progressive understanding

### 2. Concrete Examples
- Abstract patterns need real entities
- Multiple domains validate generality
- Edge cases reveal limitations
- Examples guide naming

### 3. Clear Constraints
- Technical requirements upfront
- Non-negotiables identified
- Integration points defined
- Performance expectations set

### 4. Documentation Throughout
- Capture decisions as made
- Note rejected approaches
- Record rationale
- Keep examples

## Anti-Patterns to Avoid

### Human Anti-Patterns
- ❌ Over-specifying initially
- ❌ Not challenging proposals
- ❌ Accepting without examples
- ❌ Skipping documentation

### AI Anti-Patterns
- ❌ Single solution only
- ❌ No tradeoff analysis
- ❌ Abstract without concrete
- ❌ Missing edge cases

## Metrics for Success

### Design Quality
- [ ] Multiple approaches explored
- [ ] Patterns validated with examples
- [ ] Tradeoffs clearly documented
- [ ] Decisions have rationale

### Process Quality
- [ ] 3+ iteration cycles
- [ ] Real examples used
- [ ] Challenges addressed
- [ ] Documentation complete

### Output Quality
- [ ] ADR captures journey
- [ ] Implementation plan clear
- [ ] Examples provided
- [ ] Tickets created

## Template Usage

### Starting a New Design Discovery

```markdown
I want to explore [TOPIC]. Let's use the AI-assisted design process:

1. Start with open exploration of approaches
2. I'll challenge and refine
3. We'll validate with real examples
4. Document in an ADR

Context:
- [Key constraints]
- [Integration requirements]
- [Success criteria]

Initial thoughts:
- [Any initial ideas]
```

### Documenting the Process

Create these artifacts:
1. `.claude/ai-docs/discovery-[topic]-context.md`
2. `.claude/ai-docs/discovery-[topic]-approach-*.md`
3. `docs/decisions/ADR-XXX-[topic].md`
4. `.claude/specs/[topic]-implementation.md`

## Example Success: Pattern Stack

### Timeline
- 2 hours exploration
- 1 hour refinement
- 30 minutes validation
- 1 hour documentation

### Outcomes
- 7 core patterns identified
- 3-stage progression designed
- 27 implementation tickets
- Complete ADR

### Key Moments
- "Where does CustomerFeature come from?" → Base class design
- "Transactional influenced too much" → EventPattern rename
- "YAML for config?" → Pattern class decision
- Multi-pattern challenge → Inheritance solution

## Conclusion

The AI-assisted design process works best when:
1. Human provides vision and challenges
2. AI generates options and patterns
3. Both iterate through examples
4. Documentation captures journey
5. Implementation plan emerges naturally

This template can be applied to any architectural decision, technical design, or framework development task.
