# Linear Status Command

Show comprehensive Linear project status including team summary, active cycles, and key metrics.

## Usage
```
/linear-status [team-id]
```

## Parameters
- `team-id` (optional): Specific team ID to focus on. If not provided, shows all teams.

## Output
- Team overview with member count
- Active cycle progress
- Issue distribution by state
- Recent activity summary
- Blocked issues requiring attention

## Example
```
/linear-status
/linear-status BE  # Focus on backend team
```

## Implementation Details
This command provides a high-level dashboard view of your Linear workspace, helping you quickly understand:
- Which teams are active
- Current sprint/cycle progress
- Bottlenecks (blocked issues)
- Work distribution across states

The command aggregates data from multiple Linear API calls to provide a comprehensive overview in a single view.
