# Linear Project Management Guide

This document consolidates all Linear documentation and guidance for the PodPal project.

## Project Overview

PodPal is a transcript-based podcast editor that transforms 10-15 hours of editing work into a 60-second automated process. The project follows an Atomic Architecture v2.0 pattern and uses Linear for comprehensive project management.

## Current Project Status

### Team Structure
- **PodPal (POD)**: Main parent team with 1 issue
- **PodPal-Backend (BACK)**: Backend development team with 13 issues  
- **Lead Developer**: dug.mcfarlane@icloud.com (Admin)

### Active Phase: Foundation & Setup (BACK-1)

**Total Issues**: 14 (1 in POD, 13 in BACK)

**Status Distribution**:
- Todo: 5 issues (35.7%)
- Backlog: 9 issues (64.3%)
- In Progress: 0 issues
- Done: 0 issues

**Priority Distribution**:
- Urgent (P1): 10 issues
- High (P2): 3 issues
- Medium (P3): 1 issue

## Architecture & Technical Stack

The project follows **Atomic Architecture v2.0 with Domain Objects Pattern**:

```
ORGANISMS (User Interfaces) → HTTP APIs, CLI, WebSockets
    ↓
MOLECULES (Orchestration) → API Facades, Workflows
    ↓
FEATURES (Domain Objects) → Models, Domain Objects, Schemas
    ↓
ATOMS (Foundation) → Shared utilities, media processing, transcription
```

**Core Technologies**:
- Backend: FastAPI, SQLAlchemy 2.0, PostgreSQL
- Media Processing: FFmpeg for audio/video manipulation
- Transcription: OpenAI Whisper/WhisperX for speech-to-text
- Storage: S3/MinIO for file storage
- Package Manager: uv for Python dependency management

## Linear Organization Pattern

Since this is primarily a solo project, we use a simplified but structured approach:

### 1. Projects = Major Phases
Each development phase becomes a Linear project:
- **Phase 1: Foundation & Setup** (Core data pipeline and foundation)
- **Phase 2: Enhanced Features** (Advanced editing capabilities)
- **Phase 3: Production Ready** (Optimization and deployment)

### 2. Issues = Features/Components
Major features or system components become issues:
- Data Pipeline Setup
- Core Data Models Implementation
- Storage Layer Integration
- Media Processing Foundation
- Transcription Engine
- API Structure

### 3. Sub-issues = Specific Tasks
Concrete implementation tasks become sub-issues:
- "Create FastAPI project structure"
- "Implement Podcast domain object"
- "Add S3/MinIO storage atoms"
- "Integrate Whisper transcription"

## Label System

### Current Labels
- **Type Labels**: `Bug`, `Feature`, `Improvement`
- **Component Labels**: `backend`, `frontend`, `data`, `infrastructure`

### Recommended Additional Labels
- `analytics` - Analytics and calculations
- `api` - API endpoint development
- `database` - Schema design and migrations
- `testing` - Test creation and maintenance
- `documentation` - Docs and references
- `performance` - Optimization work
- `security` - Security measures
- `ux` - User experience improvements
- `devops` - CI/CD and deployment

## Issue Creation Patterns

### Project Naming Convention
```
Phase N: [Descriptive Name]
```
Example: "Phase 1: Foundation & Setup"

### Issue Title Templates

**Feature Issue**:
```
[Component]: [Feature Name]
```
Example: "Transcription: Implement word-level timestamps"

**Bug Issue**:
```
[Component] Bug: [Description]
```
Example: "API Bug: Transcript endpoint returns 500 on missing file"

**Infrastructure Issue**:
```
Infra: [Task Description]
```
Example: "Infra: Set up PostgreSQL with Docker"

### Issue Description Template
```markdown
## Overview
Brief description of what needs to be done and why.

## Requirements
- [ ] Specific requirement 1
- [ ] Specific requirement 2

## Technical Details
Any relevant technical information, constraints, or dependencies.

## Acceptance Criteria
- [ ] Criteria 1
- [ ] Criteria 2

## References
- Link to design doc
- Link to related issues
```

## Priority Guidelines

Use Linear's priority system (0-4):
- **Urgent (1)**: Breaking bugs, security issues
- **High (2)**: Core features blocking other work
- **Normal (3)**: Standard features and improvements
- **Low (4)**: Nice-to-have features, minor improvements
- **None (0)**: Backlog items, future considerations

## Linear GraphQL API Integration

The project has complete Linear GraphQL API access through the Linear MCP integration.

### Key Operations Available
- **Issue Management**: Create, update, batch operations, labeling
- **Project Management**: Create projects with milestones and timelines
- **Team Configuration**: Workflow states, labels, templates
- **Advanced Features**: Analytics, reporting, webhook management

### Quick Queries

**Create Issue**:
```graphql
mutation CreateIssue($input: IssueCreateInput!) {
  issueCreate(input: $input) {
    success
    issue {
      id
      identifier
      title
      url
    }
  }
}
```

**List Team Issues**:
```graphql
query ListIssues($teamId: String!) {
  team(id: $teamId) {
    issues(filter: { state: { type: { nin: ["completed", "canceled"] } } }) {
      nodes {
        id
        identifier
        title
        priority
        state { name }
        assignee { name }
      }
    }
  }
}
```

### Team IDs
- **PodPal Backend**: Use for BACK-prefixed issues
- Always specify teamId when creating issues via API

## Current Foundation Phase Tasks

### Immediate Priorities (P1 - Urgent)
1. **BACK-2**: Project Setup - Initialize FastAPI with pattern-stack
2. **BACK-3**: Data Models - Implement core SQLAlchemy models
3. **BACK-8**: Initialize pattern-stack project
4. **BACK-9**: Create core data models
5. **BACK-10**: Implement storage atoms

### Implementation Workflow
1. Complete BACK-2 (Project Setup) first
2. Work on BACK-3 (Data Models) and BACK-8 (Pattern-stack) in parallel
3. Implement atoms (BACK-4, BACK-5, BACK-6) after models
4. Set up API structure (BACK-7) last

## Core Domain Objects

The project defines these key domain objects:
- **Podcast**: Main content container with episodes
- **Episode**: Individual podcast episodes with metadata
- **Transcript**: Word-level timestamped transcriptions
- **Cut**: Edit tracking with precise timestamps
- **EditProfile**: User preferences for editing automation
- **User**: Authentication and content ownership

## Development Workflow

### GitHub Integration
All Linear issues are linked to GitHub issues in the PodcastPartner organization:
- Repository: PodcastPartner/Backend
- Issues #1-13 created and linked
- Branch naming follows Linear issue identifiers

### Workflow States
1. **Backlog**: Initial state for new issues
2. **Todo**: Ready for development
3. **Planning**: In design phase
4. **In Progress**: Active development
5. **In Review**: Code review phase
6. **Done**: Completed
7. **Canceled/Duplicate**: Closed states

## Best Practices

### 1. Break Down Work
- Keep issues small and actionable (1-3 days of work)
- Use sub-issues for independent tasks
- Separate research from implementation

### 2. Maintain Context
- Link related issues using Linear's referencing
- Add relevant labels to every issue
- Include code file links in descriptions

### 3. Track Progress
- Update issue status as work progresses
- Add comments for decisions or blockers
- Close issues promptly when complete

### 4. Project Management
- Set realistic target dates
- Review project descriptions regularly
- Use progress metrics for timeline assessment

## Testing & Quality Strategy

### Testing Approach
- Target: 80%+ test coverage per module
- Method: Test-driven development
- Framework: pytest with async support

### Code Quality
- Pre-commit hooks: black, isort, mypy, ruff
- Architecture enforcement through custom linting
- Type safety with Pydantic and type hints

## Project Management Commands

### Common uv Commands
```bash
# Install dependencies
uv sync

# Run development server  
uv run uvicorn app.main:app --reload

# Run tests
uv run pytest

# Run specific test
uv run pytest app/__tests__/features/podcast/test_podcast.py::TestPodcast::test_generate_transcript

# Format code
uv run black app/
uv run isort app/

# Type checking
uv run mypy app/

# Database migrations
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "description"
```

## Linear MCP Usage Notes

When using Linear MCP for issue management:

1. **Always specify teamId**: Use the appropriate team ID for BACK issues
2. **Use meaningful titles**: Follow naming conventions above
3. **Set relationships**: Use `parentId` for sub-issues
4. **Apply labels**: Use `labelIds` array for categorization
5. **Link to projects**: Use `projectId` when adding to projects

## Next Steps & Recommendations

### Immediate Actions
1. Start Phase 1 Implementation: Move BACK-2 to "In Progress"
2. Prioritize Foundation: Complete setup before parallel work
3. Set Up Development Environment: Docker, PostgreSQL, Redis, MinIO

### Risk Mitigation
- No cycles defined yet - consider 2-week sprints
- Single developer - document for knowledge transfer
- Need to move from planning to active development

## Conclusion

The PodPal project is well-architected with comprehensive Linear integration. The foundation phase has been thoroughly planned with 13 detailed tasks. The project follows modern best practices with atomic architecture, domain-driven design, and focus on maintainability.

**Key Strengths**:
- Clear architecture and separation of concerns
- Detailed technical specifications for each component
- Modern async tech stack
- Comprehensive testing strategy
- Full Linear GraphQL API integration

**Areas for Focus**:
- Begin active development (move from planning to implementation)
- Set up development cycles/sprints
- Establish velocity metrics as work progresses

The project is ready to transition from planning to active development with the foundational setup tasks.