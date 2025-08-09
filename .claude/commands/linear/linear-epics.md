# Linear Epics Command

Display all epics (initiatives) with their progress, child issues, and completion metrics.

## Usage
```
/linear-epics [options]
```

## Options
- `--team <team-id>`: Filter epics by team (PTS, BE, FRO)
- `--status <status>`: Filter by status (notStarted, inProgress, completed, paused)
- `--include-archived`: Include archived epics
- `--show-hierarchy`: Display epic hierarchy (parent/child relationships)
- `--detailed`: Show all child issues for each epic

## Output Format
For each epic:
```
EPIC: [Team] Epic Title
Status: In Progress | Owner: John Doe
Progress: ████████░░ 80% (8/10 issues)
Target Date: 2025-08-15

Child Issues:
  ✓ PTS-123: Setup CI/CD pipeline
  ✓ PTS-124: Configure pre-commit hooks
  ⚡ PTS-125: Add test coverage reporting
  ○ PTS-126: Setup deployment workflows

Related Projects:
  - Pattern Stack Infrastructure
  - Q3 2025 Deliverables
```

## Examples
```
/linear-epics
/linear-epics --team PTS --status inProgress
/linear-epics --show-hierarchy
/linear-epics --detailed --team BE
```

## Epic Hierarchy
Pattern Stack supports flexible epic placement:
- **PTS Team Epics**: Cross-team coordination, infrastructure, DevOps
- **BE Team Epics**: Backend-specific feature development
- **FRO Team Epics**: Frontend-specific feature development

Epics can have parent-child relationships:
```
PTS Epic: Authentication System
  ├── BE Epic: Backend Auth Implementation
  └── FRO Epic: Frontend Auth Components
```

## Implementation Details
This command provides comprehensive epic tracking by:
- Aggregating issues under each epic
- Calculating completion percentages
- Showing blocking dependencies
- Tracking against target dates
- Supporting multi-level epic hierarchies
