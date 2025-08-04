# Linear GraphQL API - Complete Entity Reference

## Summary
- **Total Operations**: 444 (142 Queries, 302 Mutations, 0 Subscriptions)
- **Entity Types**: 383 total objects
- **Input Types**: 292 for creating/updating entities
- **Enum Types**: 55 for various options

## Core Entities and Their Capabilities

### 📊 Issue (Core Entity)
**Queries Available:**
- `issue`, `issues`, `searchIssues`, `issueImportFinishGithubOAuth`
- `issueFilterSuggestion`, `issuePriorityValues`, `issueRelation`
- `issueLabel`, `issueLabels`, `issueImportCheckCSV`, `issueImportFinishGithubOAuth`

**Mutations Available:**
- `issueCreate`, `issueUpdate`, `issueBatchUpdate`, `issueArchive`, `issueUnarchive`, `issueDelete`
- `issueAddLabel`, `issueRemoveLabel`, `issueSubscribe`, `issueUnsubscribe`
- `issueRelationCreate`, `issueRelationUpdate`, `issueRelationDelete`
- `issueReminder`, `issueReminderDelete`, `issueImportCreateJira`, `issueImportCreateGithub`

**Key Relationships:**
- → Team, Cycle, Project, Milestone, Initiative
- → User (assignee, creator, supervisor)
- → Issue (parent/children, related, duplicates, blocks)
- → Comments, Attachments, History, Labels, Subscribers

### 👥 Team
**Queries:** `team`, `teams`, `teamMembership`, `teamMemberships`

**Mutations:**
- `teamCreate`, `teamUpdate`, `teamArchive`, `teamDelete`
- `teamMembershipCreate`, `teamMembershipUpdate`, `teamMembershipDelete`
- `teamKeyDelete`, `teamCyclesDelete`

**Key Relationships:**
- → Users (members), Issues, Projects, Cycles
- → WorkflowStates, Labels, Templates, Webhooks

### 📁 Project
**Queries:** 
- `project`, `projects`, `searchProjects`, `projectUpdate`, `projectUpdates`
- `projectLabel`, `projectLabels`, `projectMilestone`, `projectMilestones`
- `projectRelation`, `projectRelations`, `projectStatus`, `projectStatuses`

**Mutations:**
- `projectCreate`, `projectUpdate`, `projectArchive`, `projectUnarchive`, `projectDelete`
- `projectLinkCreate`, `projectLinkDelete`, `projectMilestoneCreate`, `projectMilestoneUpdate`
- `projectUpdateCreate`, `projectUpdateUpdate`, `projectUpdateDelete`
- `projectStatusCreate`, `projectStatusUpdate`, `projectStatusDelete`

**Key Relationships:**
- → Teams, Issues, Milestones, Documents
- → Roadmaps, Initiatives, Updates, Links

### 🔄 Cycle (Sprint Management)
**Queries:** `cycle`, `cycles`

**Mutations:**
- `cycleCreate`, `cycleUpdate`, `cycleArchive`, `cycleShiftAll`
- `autoArchiveNotification`

**Key Relationships:**
- → Team, Issues, CompletedIssueCountHistory

### 👤 User
**Queries:** 
- `user`, `users`, `viewer`, `userSettings`
- `administrableTeams`, `availableUsers`, `ssoUrlFromEmail`

**Mutations:**
- `userUpdate`, `userPromoteAdmin`, `userDemoteAdmin`, `userSuspend`
- `userSettingsUpdate`, `userSettingsFlagsUpdate`, `userSubscribeToNewsletter`
- `userDiscordConnect`, `userExternalUserDisconnect`

**Key Relationships:**
- → Teams, AssignedIssues, CreatedIssues
- → Notifications, CustomViews, Favorites

### 📝 Document
**Queries:** `document`, `documents`, `searchDocuments`, `documentContentHistory`

**Mutations:**
- `documentCreate`, `documentUpdate`, `documentArchive`, `documentDelete`

**Key Relationships:**
- → Project, Initiative, Creator, Content

### 💬 Comment
**Queries:** `comment`, `comments`

**Mutations:**
- `commentCreate`, `commentUpdate`, `commentDelete`
- `commentResolve`, `commentUnresolve`

**Key Relationships:**
- → Issue, User, Parent (threading), Reactions

### 📎 Attachment
**Queries:** 
- `attachment`, `attachments`, `attachmentSources`
- `attachmentsForURL`, `attachmentSource`

**Mutations:**
- `attachmentCreate`, `attachmentUpdate`, `attachmentArchive`
- `attachmentLinkGitHubIssue`, `attachmentLinkGitHubPR`, `attachmentLinkGitLabMR`
- `attachmentLinkJiraIssue`, `attachmentLinkSlack`, `attachmentLinkDiscord`
- `attachmentLinkZendesk`, `attachmentLinkIntercom`, `attachmentLinkFront`

**Key Relationships:**
- → Issue, ExternalSource, Creator

### 🔗 Webhook
**Queries:** `webhook`, `webhooks`, `webhookPayload`

**Mutations:**
- `webhookCreate`, `webhookUpdate`, `webhookDelete`

**Key Relationships:**
- → Team, Creator, AllPublicTeams flag

### 🛠️ WorkflowState
**Queries:** `workflowState`, `workflowStates`

**Mutations:**
- `workflowStateCreate`, `workflowStateUpdate`, `workflowStateArchive`

**Key Relationships:**
- → Team, Issues, Type (backlog/unstarted/started/completed/canceled)

### 🏷️ Label System
**IssueLabel:**
- Queries: `issueLabel`, `issueLabels`
- Mutations: `issueLabelCreate`, `issueLabelUpdate`, `issueLabelArchive`

**ProjectLabel:**
- Queries: `projectLabel`, `projectLabels`
- Mutations: `projectLabelCreate`, `projectLabelUpdate`, `projectLabelArchive`

### 🎯 Initiative
**Queries:** 
- `initiative`, `initiatives`, `initiativeUpdate`, `initiativeUpdates`
- `initiativeRelation`, `initiativeRelations`, `initiativeStatus`, `initiativeStatuses`

**Mutations:**
- `initiativeCreate`, `initiativeUpdate`, `initiativeArchive`, `initiativeDelete`
- `initiativeUpdateCreate`, `initiativeUpdateUpdate`, `initiativeUpdateDelete`
- `initiativeRelationCreate`, `initiativeRelationUpdate`, `initiativeRelationDelete`

**Key Relationships:**
- → Projects, Milestones, Updates, Status

### 🔌 Integration
**Queries:** 
- `integration`, `integrations`, `integrationTemplates`
- `integrationHasScopes`, `integrationResource`, `integrationResources`

**Mutations (54 total for various services):**
- GitHub, GitLab, Jira, Slack, Discord, Zendesk, Intercom
- Front, Sentry, PagerDuty, Figma, Notion, LinearPreview
- Each with Create/Update/Delete/Request operations

### 🏢 Organization
**Queries:** 
- `organization`, `organizationExists`, `organizationInvite`, `organizationInvites`
- `organizationDomain`, `organizationDomainClaimRequest`

**Mutations:**
- `organizationUpdate`, `organizationInviteCreate`, `organizationInviteDelete`
- `organizationDomainCreate`, `organizationDomainVerify`, `organizationDomainDelete`
- `organizationStartPlusTrial`, `organizationCancelDelete`

### 📊 Additional Entities

**Notification System:**
- Queries: `notification`, `notifications`, `notificationSubscriptions`
- Mutations: `notificationCreate`, `notificationUpdate`, `notificationArchive`

**Custom Views:**
- Queries: `customView`, `customViews`
- Mutations: `customViewCreate`, `customViewUpdate`, `customViewDelete`

**Favorites:**
- Queries: `favorite`, `favorites`
- Mutations: `favoriteCreate`, `favoriteUpdate`, `favoriteDelete`

**Audit Logging:**
- Queries: `auditEntry`, `auditEntries`, `auditEntryTypes`

**API Keys:**
- Queries: `apiKeys`
- Mutations: `apiKeyCreate`, `apiKeyDelete`

**Roadmaps:**
- Queries: `roadmap`, `roadmaps`, `roadmapToProject`
- Mutations: `roadmapCreate`, `roadmapUpdate`, `roadmapArchive`

**Customer Tracking:**
- Queries: `customer`, `customers`, `customerNeed`, `customerNeeds`
- Mutations: `customerCreate`, `customerUpdate`, `customerDelete`

### 🔑 Key Input Types
- `IssueCreateInput` / `IssueUpdateInput`
- `ProjectCreateInput` / `ProjectUpdateInput`
- `TeamCreateInput` / `TeamUpdateInput`
- `DocumentCreateInput` / `DocumentUpdateInput`
- `WebhookCreateInput` / `WebhookUpdateInput`
- Various filter types: `IssueFilter`, `ProjectFilter`, `TeamFilter`, etc.

### 📋 Notable Features
- **Batch Operations**: `issueBatchUpdate` for bulk changes
- **Import Systems**: GitHub, Jira, CSV imports
- **Slack/Discord Integration**: Deep linking and notifications
- **Time Tracking**: Estimates, cycles, schedules
- **SLA Management**: First response/close times
- **Triage System**: Auto-assignment and routing
- **Template System**: Issue and project templates
- **OAuth Support**: GitHub, GitLab, Google, Slack SSO