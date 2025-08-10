# Linear GraphQL - Quick Query Reference

## Common Queries I Can Use

### 🔍 Get Team Info
```graphql
query GetTeam($teamId: String!) {
  team(id: $teamId) {
    id
    name
    key
    issues { totalCount }
    projects { nodes { id name } }
  }
}
```

### 📋 List Issues
```graphql
query ListIssues($teamId: String!, $first: Int = 50) {
  team(id: $teamId) {
    issues(first: $first, filter: { state: { type: { nin: ["completed", "canceled"] } } }) {
      nodes {
        id
        identifier
        title
        priority
        state { name }
        assignee { name }
        labels { nodes { name } }
      }
    }
  }
}
```

### ➕ Create Issue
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

### 🏗️ Create Project
```graphql
mutation CreateProject($input: ProjectCreateInput!) {
  projectCreate(input: $input) {
    success
    project {
      id
      name
      url
    }
  }
}
```

### 🏷️ Add Label to Issue
```graphql
mutation AddLabel($issueId: String!, $labelId: String!) {
  issueAddLabel(id: $issueId, labelId: $labelId) {
    success
    issue {
      labels { nodes { name } }
    }
  }
}
```

### 📊 Get Project Status
```graphql
query GetProject($projectId: String!) {
  project(id: $projectId) {
    name
    status { name }
    progress
    issues { totalCount }
    completedIssues: issues(filter: { state: { type: { eq: "completed" } } }) {
      totalCount
    }
  }
}
```

### 🔄 Create Cycle
```graphql
mutation CreateCycle($input: CycleCreateInput!) {
  cycleCreate(input: $input) {
    success
    cycle {
      id
      name
      startsAt
      endsAt
    }
  }
}
```

### 💬 Add Comment
```graphql
mutation AddComment($input: CommentCreateInput!) {
  commentCreate(input: $input) {
    success
    comment {
      id
      body
      user { name }
    }
  }
}
```

### 📈 Team Analytics
```graphql
query TeamAnalytics($teamId: String!) {
  team(id: $teamId) {
    name
    activeCycle {
      name
      progress
      issues { totalCount }
    }
    issues(filter: { completedAt: { gte: "-P7D" } }) {
      totalCount
    }
  }
}
```

### 🎯 Bulk Update Issues
```graphql
mutation BulkUpdate($ids: [String!]!, $input: IssueUpdateInput!) {
  issueBatchUpdate(ids: $ids, input: $input) {
    success
    issues {
      id
      state { name }
    }
  }
}
```

## Quick Variables Examples

### Create Issue
```json
{
  "input": {
    "teamId": "team-uuid",
    "title": "New Feature",
    "description": "Description here",
    "priority": 2,
    "labelIds": ["label-uuid"]
  }
}
```

### Create Project
```json
{
  "input": {
    "teamId": "team-uuid",
    "name": "Q1 2024 Goals",
    "description": "Quarterly objectives",
    "targetDate": "2024-03-31"
  }
}
```

### Bulk Update
```json
{
  "ids": ["issue-id-1", "issue-id-2"],
  "input": {
    "stateId": "state-uuid",
    "priority": 1
  }
}
```

## Common Filters

### Issue Filters
```graphql
filter: {
  assignee: { id: { eq: "user-id" } }
  state: { type: { in: ["started", "unstarted"] } }
  labels: { some: { name: { eq: "bug" } } }
  priority: { gte: 2 }
  createdAt: { gte: "-P7D" }
}
```

### Ordering
```graphql
orderBy: updatedAt  # or createdAt, priority
```

### Pagination
```graphql
first: 50
after: "cursor"
```
