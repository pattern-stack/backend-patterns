# Agentic SDLC Platform - Product Requirements Document

**Version:** 1.1
**Date:** 2025-10-25
**Status:** Ready for Implementation

---

## 1. Overview

### Vision
Build production-grade infrastructure abstractions for task management and version control that enable agentic SDLC workflows. The platform provides clean, swappable backends for Linear/GitHub task tracking and Git operations, built on Pattern Stack's proven architecture patterns.

### Core Value Proposition
- **Cloud-native state management** - PostgreSQL-backed sessions work across machines
- **Provider abstraction** - Swap Linear ↔ GitHub ↔ future providers without code changes
- **Clean architecture** - Pattern Stack foundation prevents technical debt
- **Full observability** - Event-driven audit logging tracks every operation
- **Infrastructure-first** - Build the foundation, add workflows later

### Success Criteria
- ✅ Task Management subsystem with Linear, GitHub, Memory backends
- ✅ VCS subsystem with Git, Memory backends
- ✅ Session state persists to Pattern Stack's Postgres
- ✅ Switch backends via configuration
- ✅ Full audit trail of all operations in Events table
- ✅ CLI commands expose all infrastructure operations
- ✅ Memory backends enable testing without external API dependencies

---

## 2. Architecture Summary

Built on **Pattern Stack** (Atomic Architecture v2.1):

```
Atoms (Infrastructure Subsystems)
├── task_management/    → Linear, GitHub, Memory backends
└── vcs/                → Git, Memory backends

Features (Data Services)
├── sessions/           → Session CRUD (tracks work sessions)
└── events/             → Event logging (audit trail)

Molecules (Orchestration)
└── entities/
    └── session_entity  → Orchestrates session lifecycle

Organisms (Interfaces)
└── cli/                → Command-line interface for all operations
```

**Key Architectural Decisions:**
- **Ephemeral work items** - Don't persist Linear/GitHub issues (fetch on demand)
- **Infrastructure subsystems** - Provider adapters follow Pattern Stack's Cache subsystem pattern
- **Session-centric** - All operations scoped to a Session
- **Event-driven logging** - Every operation emits an Event for observability
- **Test doubles** - Memory backends enable fast testing without external APIs
- **Use Pattern Stack services** - Leverage existing Postgres, Redis, Docker setup

---

## 3. Core Components

### 3.1 Infrastructure Subsystems (Atoms)

**Task Management Subsystem** (`atoms/task_management/`)
- Abstract interface: `TaskManagementBase`
- Backends: Linear, GitHub, Memory
- Operations:
  - `get_issue(issue_id)` - Fetch issue details
  - `update_status(issue_id, status)` - Update issue state
  - `add_comment(issue_id, body)` - Add comment
  - `create_issue(...)` - Create new issue (provider-dependent)
- Data models: `WorkItem`, `Comment` (Pydantic, NOT database models)

**VCS Subsystem** (`atoms/vcs/`)
- Abstract interface: `VCSBase`
- Backends: Git (subprocess + GitHub CLI), Memory
- Operations:
  - `get_status()` - Get repo status
  - `create_branch(name)` - Create new branch
  - `commit(message, files)` - Commit changes
  - `push(branch)` - Push to remote
  - `create_pr(title, body, base)` - Create pull request
- Data models: `RepoStatus`, `Branch`, `Commit`, `PullRequest` (Pydantic)

### 3.2 Data Layer (Features)

**Sessions Feature** (`features/sessions/`)
- Model: `Session(BasePattern, ActorPattern)`
- Fields:
  - `session_id` - Unique identifier (str, indexed)
  - `issue_ids` - List of related issue IDs
  - `status` - Session status (active, completed, failed, abandoned)
  - `branch_name` - Associated git branch
  - `provider` - Task backend used (linear, github)
  - ActorPattern adds: created_by, created_at, updated_by, updated_at
- Service: CRUD operations, status transitions
- Repository: Database access layer

**Events Feature** (`features/events/`)
- Model: `Event(BasePattern)`
- Fields:
  - `session_id` - Foreign key to Session
  - `event_type` - Event category (BRANCH_CREATED, COMMENT_ADDED, etc.)
  - `provider` - Which backend performed action
  - `success` - Boolean success flag
  - `details` - JSON details about the event
- Service: Create events, query by session
- Repository: Database access layer

### 3.3 Orchestration (Molecules)

**SessionEntity**
- Orchestrates session lifecycle across all infrastructure subsystems
- Methods:
  - `start(issue_id, session_id)` - Initialize new session
  - `create_branch(branch_name)` - Create branch via VCS + log event
  - `add_comment(issue_id, body)` - Add comment via task manager + log event
  - `complete()` - Mark session complete
  - `_log_event(event_type, ...)` - Internal event logging
- Coordinates: SessionService, EventService, TaskManager, VCS

### 3.4 User Interface (Organisms)

**CLI** (`organisms/cli/`)
- Command groups: task, vcs, session
- Commands expose ALL infrastructure operations for testing/usage
- Pretty output with Rich library

---

## 4. Development Phases

### **Phase 0: Foundation** (Sequential - 1 hour)

**Repo Setup**
- [ ] Create new repo: `agentic-sdlc`
- [ ] Add Pattern Stack as dependency in `pyproject.toml`
- [ ] Copy Pattern Stack's `docker-compose.yml` and `Makefile`
- [ ] Create directory structure:
  ```
  agentic-sdlc/
  ├── atoms/
  │   ├── task_management/
  │   └── vcs/
  ├── features/
  │   ├── sessions/
  │   └── events/
  ├── molecules/
  │   └── entities/
  ├── organisms/
  │   └── cli/
  └── __tests__/
  ```

**Pattern Stack Services**
- [ ] Spin up services: `make services-up` (uses Pattern Stack's Postgres + Redis)
- [ ] Verify Postgres: `make db-shell`
- [ ] Verify Redis: `make redis-cli`
- [ ] Create database: `agentic_sdlc`

**Success:** Services running, repo structure in place

---

### **Phase 1: Core Infrastructure** (Parallel - 4-6 hours)

#### **Phase 1A: Data Models** (2 hours)
Can work independently

**Sessions Feature**
- [ ] Create `features/sessions/models.py`
  ```python
  from pattern_stack.atoms.patterns import BasePattern, ActorPattern, Field

  class Session(BasePattern, ActorPattern):
      __tablename__ = "sessions"

      session_id = Field(str, required=True, unique=True, index=True)
      issue_ids = Field(list[str], default_factory=list)
      status = Field(str, default="active", choices=["active", "completed", "failed", "abandoned"])
      branch_name = Field(str, nullable=True)
      provider = Field(str, nullable=True)
  ```
- [ ] Create `features/sessions/schemas/` (Pydantic schemas)
- [ ] Create `features/sessions/service.py` (SessionService extends Pattern Stack's service pattern)
- [ ] Create `features/sessions/repository.py` (SessionRepository extends Pattern Stack's repository pattern)
- [ ] Write unit tests

**Events Feature**
- [ ] Create `features/events/models.py`
  ```python
  from pattern_stack.atoms.patterns import BasePattern, Field
  from uuid import UUID

  class Event(BasePattern):
      __tablename__ = "events"

      session_id = Field(UUID, foreign_key="sessions.id", required=True, index=True)
      event_type = Field(str, required=True)
      provider = Field(str, required=True)
      success = Field(bool, default=True)
      details = Field(dict, default_factory=dict)
  ```
- [ ] Create `features/events/schemas/`
- [ ] Create `features/events/service.py`
- [ ] Create `features/events/repository.py`
- [ ] Write unit tests

**Migration & Verification**
- [ ] Generate Alembic migration (using Pattern Stack's migration setup)
- [ ] Run migration: `make migrate`
- [ ] Test: Create session, log event, query back from Postgres

---

#### **Phase 1B: Task Management Subsystem** (2 hours)
Can work in parallel with 1A

**Abstract Interface**
- [ ] Create `atoms/task_management/base.py`
  ```python
  from abc import ABC, abstractmethod
  from .types import WorkItem, Comment

  class TaskManagementBase(ABC):
      @abstractmethod
      async def get_issue(self, issue_id: str) -> WorkItem: ...

      @abstractmethod
      async def add_comment(self, issue_id: str, body: str) -> Comment: ...

      @abstractmethod
      async def update_status(self, issue_id: str, status: str) -> bool: ...
  ```

**Types**
- [ ] Create `atoms/task_management/types.py`
  ```python
  from pydantic import BaseModel
  from enum import Enum

  class WorkItemType(str, Enum):
      PROJECT = "project"
      EPIC = "epic"
      ISSUE = "issue"
      SUB_ISSUE = "sub_issue"

  class WorkItem(BaseModel):
      id: str
      title: str
      description: str
      status: str
      type: WorkItemType

  class Comment(BaseModel):
      id: str
      body: str
      author: str
  ```

**Memory Backend**
- [ ] Create `atoms/task_management/backends/memory.py` (MemoryTaskManager)
- [ ] Implement all interface methods
- [ ] Add `create_issue()` test helper
- [ ] Write unit tests

**Factory**
- [ ] Create `atoms/task_management/factory.py`
  ```python
  from pattern_stack.atoms.config import settings
  from .base import TaskManagementBase

  def get_task_manager() -> TaskManagementBase:
      backend = settings.TASK_BACKEND

      if backend == "linear":
          from .backends.linear import LinearTaskManager
          return LinearTaskManager(settings.LINEAR_API_KEY)
      elif backend == "github":
          from .backends.github import GitHubTaskManager
          return GitHubTaskManager(settings.GITHUB_PAT)
      else:
          from .backends.memory import MemoryTaskManager
          return MemoryTaskManager()
  ```

**Configuration**
- [ ] Add to Pattern Stack settings:
  ```python
  TASK_BACKEND: str = "memory"
  LINEAR_API_KEY: str | None = None
  GITHUB_PAT: str | None = None
  ```

**Success:** Can instantiate memory backend, create/fetch issues in tests

---

#### **Phase 1C: VCS Subsystem** (2 hours)
Can work in parallel with 1A and 1B

**Abstract Interface**
- [ ] Create `atoms/vcs/base.py` (VCSBase ABC)
- [ ] Define all VCS operations as abstract methods

**Types**
- [ ] Create `atoms/vcs/types.py`
  ```python
  from pydantic import BaseModel

  class RepoStatus(BaseModel):
      is_clean: bool
      current_branch: str
      modified_files: list[str]
      staged_files: list[str]

  class Branch(BaseModel):
      name: str
      commit_sha: str

  class Commit(BaseModel):
      sha: str
      message: str
      author: str

  class PullRequest(BaseModel):
      number: int
      title: str
      url: str
  ```

**Memory Backend**
- [ ] Create `atoms/vcs/backends/memory.py` (MemoryVCS)
- [ ] Implement all interface methods (track state in dicts)
- [ ] Write unit tests

**Factory**
- [ ] Create `atoms/vcs/factory.py` (get_vcs factory)

**Configuration**
- [ ] Add to Pattern Stack settings:
  ```python
  VCS_BACKEND: str = "memory"
  REPO_PATH: str | None = None
  ```

**Success:** Can instantiate memory backend, simulate git operations in tests

---

### **Phase 2: Integration & CLI** (Sequential after Phase 1 - 3-4 hours)

#### **Phase 2A: SessionEntity** (2 hours)

**Entity Implementation**
- [ ] Create `molecules/entities/session_entity.py`
  ```python
  class SessionEntity:
      def __init__(
          self,
          session_service: SessionService,
          event_service: EventService,
          task_manager: TaskManagementBase,
          vcs: VCSBase,
      ):
          self.session_service = session_service
          self.event_service = event_service
          self.task_manager = task_manager
          self.vcs = vcs
          self.session: Optional[Session] = None

      async def start(self, issue_id: str, session_id: str) -> Session:
          """Start new session for an issue"""
          self.session = await self.session_service.create(
              session_id=session_id,
              issue_ids=[issue_id],
              status="active"
          )
          await self._log_event("SESSION_STARTED", success=True)
          return self.session

      async def create_branch(self, branch_name: str):
          """Create branch via VCS and log event"""
          branch = await self.vcs.create_branch(branch_name)
          await self.session_service.update(
              self.session.id,
              branch_name=branch_name
          )
          await self._log_event("BRANCH_CREATED", details={"branch": branch_name})

      async def add_comment(self, issue_id: str, body: str):
          """Add comment via task manager and log event"""
          await self.task_manager.add_comment(issue_id, body)
          await self._log_event("COMMENT_ADDED", details={"issue": issue_id})
  ```

**Integration Tests**
- [ ] Test: Start session → create branch → add comment → complete
- [ ] Verify: Session persists to Pattern Stack's Postgres
- [ ] Verify: Events logged for each operation
- [ ] Test using memory backends (no external APIs)

**Success:** SessionEntity orchestrates full workflow using memory backends

---

#### **Phase 2B: CLI** (1-2 hours)

**CLI Setup**
- [ ] Install: `click`, `rich`
- [ ] Create `organisms/cli/main.py`
  ```python
  import click
  from rich.console import Console

  @click.group()
  def cli():
      """Agentic SDLC Infrastructure CLI"""
      pass
  ```

**Session Commands**
- [ ] Create `organisms/cli/commands/session.py`
  ```python
  @cli.group()
  def session():
      """Session management commands"""
      pass

  @session.command()
  @click.argument("issue_id")
  async def start(issue_id: str):
      """Start a new session for an issue"""
      # Generate session_id
      # Create SessionEntity with dependencies
      # Start session
      # Pretty print with Rich

  @session.command()
  @click.argument("session_id")
  async def status(session_id: str):
      """Show session status and event log"""
      # Fetch session
      # Fetch events
      # Pretty print with Rich tables
  ```

**Task Commands**
- [ ] Create `organisms/cli/commands/task.py`
  ```python
  @cli.group()
  def task():
      """Task management commands"""
      pass

  @task.command()
  @click.argument("issue_id")
  async def get(issue_id: str):
      """Fetch and display an issue"""
      task_mgr = get_task_manager()
      issue = await task_mgr.get_issue(issue_id)
      # Pretty print

  @task.command()
  @click.argument("issue_id")
  @click.argument("comment")
  async def comment(issue_id: str, comment: str):
      """Add comment to an issue"""
      task_mgr = get_task_manager()
      await task_mgr.add_comment(issue_id, comment)
  ```

**VCS Commands**
- [ ] Create `organisms/cli/commands/vcs.py`
  ```python
  @cli.group()
  def vcs():
      """VCS operations commands"""
      pass

  @vcs.command()
  async def status():
      """Show repo status"""
      vcs = get_vcs()
      status = await vcs.get_status()
      # Pretty print

  @vcs.command()
  @click.argument("branch_name")
  async def branch(branch_name: str):
      """Create a new branch"""
      vcs = get_vcs()
      branch = await vcs.create_branch(branch_name)
      # Pretty print
  ```

**Success:** Can run all CLI commands and interact with infrastructure

---

### **Phase 3: Real Implementations** (Parallel - 4-6 hours)

#### **Phase 3A: Linear Backend** (2-3 hours)
Can work independently

**Implementation**
- [ ] Create `atoms/task_management/backends/linear.py`
- [ ] Install Linear SDK or use GraphQL client
- [ ] Implement: `get_issue`, `add_comment`, `update_status`
- [ ] Map Linear states to universal status
- [ ] Handle API errors gracefully

**Testing**
- [ ] Integration test with real Linear API (requires `LINEAR_API_KEY`)
- [ ] Test: Fetch real issue
- [ ] Test: Add comment to real issue
- [ ] Document Linear setup in README

**Success:** Can fetch real issues from Linear workspace

---

#### **Phase 3B: Git Backend** (2-3 hours)
Can work in parallel with 3A

**Implementation**
- [ ] Create `atoms/vcs/backends/git.py`
- [ ] Implement subprocess wrappers for git commands:
  ```python
  async def _run_git(self, args: list[str]) -> str:
      result = await asyncio.create_subprocess_exec(
          "git", *args,
          stdout=asyncio.subprocess.PIPE,
          stderr=asyncio.subprocess.PIPE
      )
      stdout, _ = await result.communicate()
      return stdout.decode()
  ```
- [ ] Implement: `get_status`, `create_branch`, `commit`, `push`
- [ ] Integrate GitHub CLI for PR creation: `gh pr create`
- [ ] Handle merge conflicts detection

**Testing**
- [ ] Integration test with real git repo
- [ ] Test: Create branch, commit, push
- [ ] Test: Create PR via GitHub CLI
- [ ] Document git/GitHub CLI setup in README

**Success:** Can perform real git operations and create PRs

---

#### **Phase 3C: GitHub Issues Backend** (Optional - 2-3 hours)
Can work in parallel with 3A and 3B

**Implementation**
- [ ] Create `atoms/task_management/backends/github.py`
- [ ] Use GitHub CLI or REST API
- [ ] Implement: `get_issue`, `add_comment`, `update_status`
- [ ] Map GitHub issue states to universal status

**Testing**
- [ ] Integration test with real GitHub repo (requires `GITHUB_PAT`)
- [ ] Test: Fetch issue
- [ ] Test: Add comment
- [ ] Document GitHub setup in README

**Success:** Can manage GitHub issues via CLI

---

### **Phase 4: Polish & Documentation** (1-2 hours)

**Documentation**
- [ ] Create comprehensive README:
  - Quickstart guide
  - Architecture overview
  - Configuration guide (Linear, GitHub, git setup)
  - CLI usage examples for all commands
  - Pattern Stack services reference
- [ ] Create architecture diagram
- [ ] Document all environment variables
- [ ] Add inline code documentation

**Configuration Management**
- [ ] `adw config setup` - Interactive provider setup wizard
- [ ] Validate configurations on startup
- [ ] Better error messages for missing config

**CLI Polish**
- [ ] Consistent Rich output styling
- [ ] Progress indicators for long operations
- [ ] Color-coded status messages
- [ ] Table formatting for lists

**Testing**
- [ ] Ensure 80%+ test coverage
- [ ] Add integration test suite
- [ ] Document how to run tests

**Success:** Production-ready infrastructure library with excellent DX

---

## 5. Parallelization Strategy

### **Parallel Work Streams**

**Stream A: Data Layer** (Phase 1A)
- Sessions feature
- Events feature
- Migrations

**Stream B: Task Management** (Phase 1B)
- Base interface
- Memory backend
- Configuration

**Stream C: VCS** (Phase 1C)
- Base interface
- Memory backend
- Configuration

**After Phase 1 Converges:**

**Stream D: Linear** (Phase 3A)
- Linear backend implementation
- Linear integration tests

**Stream E: Git** (Phase 3B)
- Git backend implementation
- Git integration tests

**Stream F: GitHub Issues** (Phase 3C - Optional)
- GitHub backend implementation
- GitHub integration tests

### **Sequential Dependencies**
```
Phase 0 (Foundation - use Pattern Stack services)
    ↓
Phase 1A, 1B, 1C (Parallel - all independent)
    ↓
Phase 2A (SessionEntity - needs all of Phase 1)
    ↓
Phase 2B (CLI - needs SessionEntity)
    ↓
Phase 3A, 3B, 3C (Parallel - all independent)
    ↓
Phase 4 (Polish & Documentation)
```

---

## 6. Technology Stack

**Framework:** Pattern Stack (Atomic Architecture v2.1)
**Database:** PostgreSQL 16 (via Pattern Stack services)
**Cache:** Redis 7 (via Pattern Stack services)
**ORM:** SQLAlchemy 2.0 + Pattern Stack's Field abstraction
**CLI:** Click + Rich
**Testing:** Pytest + Pattern Stack testing utilities
**Deployment:** Docker Compose (Pattern Stack's setup), LXC (homelab)

---

## 7. Configuration

### Environment Variables
```bash
# Database (Pattern Stack)
DATABASE_URL=postgresql+asyncpg://pattern_stack:password@localhost:5432/agentic_sdlc

# Redis (Pattern Stack)
REDIS_URL=redis://localhost:6379

# Backend Selection
TASK_BACKEND=linear          # linear, github, memory
VCS_BACKEND=git              # git, memory

# Provider Credentials
LINEAR_API_KEY=lin_api_xxx
GITHUB_PAT=ghp_xxx

# Application
REPO_PATH=/path/to/your/repo
```

### Pattern Stack Services
```bash
# Use Pattern Stack's make commands
make services-up          # Start Postgres + Redis
make services-down        # Stop services
make db-shell            # PostgreSQL CLI
make redis-cli           # Redis CLI
make migrate             # Run migrations
```

---

## 8. Success Metrics

### MVP (End of Day 2)
- ✅ Task Management subsystem: Linear, GitHub, Memory backends working
- ✅ VCS subsystem: Git, Memory backends working
- ✅ Sessions persist to Pattern Stack's Postgres
- ✅ Events logged for all operations
- ✅ Can switch backends via config (memory → linear → github)
- ✅ CLI exposes ALL infrastructure operations
- ✅ 80%+ test coverage
- ✅ Can execute: `adw task get ISSUE-123` against real Linear
- ✅ Can execute: `adw vcs branch feat-123` and create real git branch
- ✅ Can execute: `adw session start ISSUE-123` and track in database

### Future Milestones (Post-Infrastructure)
- Add workflow orchestration layer (molecules/workflows/)
- Claude Code Agent SDK integration
- Multi-machine session resumption
- HTTP API for programmatic access
- Webhook triggers for automation
- Documentation generation features

---

## 9. References

**Design Documents:**
- Agentic SDLC Design Doc (full architecture spec)
- Pattern Stack Infrastructure Subsystems (`pattern_stack/atoms/shared/INFRASTRUCTURE-SUBSYSTEMS.md`)
- Pattern Stack Field Abstraction (`docs/FIELD_ABSTRACTION.md`)

**Code Examples:**
- Pattern Stack Cache Subsystem (`pattern_stack/atoms/cache/`)
- Finance Tracker Example (`examples/finance_tracker/`)

**Pattern Stack Services:**
- Docker Compose setup (`docker-compose.yml`)
- Makefile commands (`Makefile`)
- Database configuration (`pattern_stack/atoms/data/`)

---

## 10. Key Updates

### Version 1.1 Changes
- **Removed workflows** - Focus purely on infrastructure subsystems
- **Use Pattern Stack services** - Leverage existing Postgres, Redis, Docker setup
- **Infrastructure-first approach** - Build foundation before orchestration
- **CLI exposes all operations** - Direct access to all subsystem functionality
- **Simplified scope** - Get the abstractions right before adding complexity

### Why This Approach
- **Cleaner testing** - Test each subsystem in isolation
- **Better abstractions** - Get the interfaces right before building on them
- **Faster iteration** - Can use infrastructure immediately via CLI
- **Pattern Stack integration** - Seamlessly uses Pattern Stack's proven setup
- **Foundation for future** - Workflows, agents, webhooks can be added later

---

**Next Steps:** Begin Phase 0 - Foundation setup using Pattern Stack services
