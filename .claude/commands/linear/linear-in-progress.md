# Linear In-Progress Command

List all currently in-progress issues across teams with detailed information.

## Usage
```
/linear-in-progress [options]
```

## Options
- `--team <team-id>`: Filter by specific team
- `--assignee <user-id>`: Filter by assignee
- `--include-blocked`: Include blocked issues that were in progress
- `--verbose`: Show extended details including descriptions

## Output Format
For each in-progress issue:
- Issue identifier and title
- Assignee name
- Team designation
- Time in current state
- Related PRs (if any)
- Blocking relationships
- Labels and priority

## Examples
```
/linear-in-progress
/linear-in-progress --team BE
/linear-in-progress --assignee john.doe --verbose
/linear-in-progress --include-blocked
```

## Implementation Details
This command helps developers:
- Track active work across the organization
- Identify long-running issues
- Spot bottlenecks and dependencies
- Ensure work is progressing

The command specifically looks for issues in states like "In Progress", "In Development", or custom equivalents based on your workflow configuration.
