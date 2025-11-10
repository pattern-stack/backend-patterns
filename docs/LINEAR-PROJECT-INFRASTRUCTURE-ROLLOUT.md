# Backend Infrastructure & Molecules Layer - LINEAR Project

**Project**: Backend Infrastructure Rollout
**Team**: DEAL (Sales Patterns)
**Created**: 2025-11-09
**Status**: ✅ Planning Complete - Ready for Implementation
**Total Effort**: 36-47 hours (5-6 days)

---

## Executive Summary

This document outlines the LINEAR project structure for implementing the complete infrastructure and molecules layer for Pattern Stack's Sales Patterns application. **7 epics have been created** with proper dependencies, labels, and detailed specifications.

The project introduces:
- **3 Infrastructure Atoms**: Storage, Transcription, Job Executor
- **2 Workflow Molecules**: ActivityProcessing, UpdateApproval
- **2 API Organisms**: Activity API, Updates API

---

## Created Epics

### Phase 1: Infrastructure Atoms (Foundation) - 13-18 hours

#### ✅ DEAL-57: Epic: Storage Subsystem (atoms/storage/)
**URL**: https://linear.app/dugsapps/issue/DEAL-57
**Labels**: epic, atoms, infrastructure, backend
**Effort**: 6-8 hours
**Dependencies**: None

**Description**: Build Pattern Stack's storage subsystem following the cache subsystem architecture pattern. Provides swappable backends (Local, MinIO, S3) for file storage with a clean Protocol-based interface.

**Key Deliverables**:
- StorageBackend Protocol (upload, download, delete, get_url)
- LocalStorageBackend for development
- MinIOStorageBackend for production (S3-compatible)
- Factory pattern for backend selection
- Docker Compose MinIO setup
- Makefile integration

**File Structure**:
```
atoms/storage/
├── __init__.py
├── base.py                 # StorageBackend Protocol
├── factory.py              # get_storage_backend()
├── backends/
│   ├── __init__.py
│   ├── local.py           # LocalStorageBackend
│   └── minio.py           # MinIOStorageBackend
└── __tests__/
    ├── test_local_backend.py
    ├── test_minio_backend.py
    └── test_factory.py
```

---

#### ✅ DEAL-58: Epic: Transcription Subsystem (atoms/transcription/)
**URL**: https://linear.app/dugsapps/issue/DEAL-58
**Labels**: epic, atoms, infrastructure, backend
**Effort**: 4-6 hours (porting existing WhisperX code)
**Dependencies**: None

**Description**: Port existing WhisperX transcription subsystem to Pattern Stack atoms layer. Provides GPU-accelerated speech-to-text with speaker diarization, word-level timestamps, and multi-language support.

**Key Deliverables**:
- TranscriptionBackend Protocol
- WhisperXBackend with speaker diarization
- HTTPTranscriptionBackend for external services
- Async execution via thread pool executor
- GPU resource management

**File Structure**:
```
atoms/transcription/
├── __init__.py
├── base.py                      # TranscriptionBackend Protocol
├── factory.py                   # get_transcription_backend()
├── backends/
│   ├── __init__.py
│   ├── whisperx.py             # WhisperXBackend (GPU)
│   └── http.py                 # HTTPTranscriptionBackend
└── __tests__/
    ├── test_whisperx_backend.py  # Mocked GPU tests
    ├── test_http_backend.py
    └── test_factory.py
```

**Features**:
- Speaker diarization (who spoke when)
- Word-level timestamps
- Multi-language detection
- GPU acceleration (CUDA)
- Swappable backends

---

#### ✅ DEAL-59: Epic: Job Executor Atom (atoms/jobs/)
**URL**: https://linear.app/dugsapps/issue/DEAL-59
**Labels**: epic, atoms, infrastructure, backend
**Effort**: 3-4 hours
**Dependencies**: None

**Description**: Build lightweight async job executor for background task management. Provides concurrency control, job status tracking, and graceful error handling without heavyweight dependencies.

**Key Deliverables**:
- JobExecutor class with submit() method
- Job dataclass (status, result, error tracking)
- Semaphore-based concurrency limiting
- Global executor singleton
- Job status querying

**File Structure**:
```
atoms/jobs/
├── __init__.py
├── executor.py              # JobExecutor class
├── models.py                # Job dataclass
└── __tests__/
    ├── test_executor.py
    └── test_concurrency.py
```

**Use Cases**:
- Background transcription
- File processing
- Webhook delivery
- Async workflow orchestration

---

### Phase 2: Molecules Layer (Orchestration) - 10-14 hours

#### ✅ DEAL-60: Epic: ActivityProcessing Workflow (molecules/workflows/)
**URL**: https://linear.app/dugsapps/issue/DEAL-60
**Labels**: epic, molecules, backend
**Effort**: 6-8 hours

**Dependencies**:
- ✅ DEAL-57: Storage Subsystem
- ✅ DEAL-58: Transcription Subsystem
- ✅ DEAL-59: Job Executor
- ✅ DEAL-42: Activity feature (Complete)
- ✅ DEAL-41: Account feature (Complete)

**Description**: Orchestrate activity creation with file uploads, storage, and transcription. Coordinates ActivityService (features), Storage atom, Transcription atom, and Job Executor for seamless voice/file/text activity processing.

**Workflow Methods**:
1. `process_voice_activity()` - Upload audio → queue transcription → return processing status
2. `process_file_activity()` - Upload file → return completed activity
3. `process_text_activity()` - Create text activity immediately
4. `_transcribe_and_update()` - Background job: transcribe → update activity

**File Structure**:
```
molecules/workflows/
├── __init__.py
├── activity_processing.py
└── __tests__/
    ├── test_activity_processing.py
    ├── test_voice_workflow.py
    ├── test_file_workflow.py
    └── test_integration.py
```

**Coordination Pattern**:
```python
class ActivityProcessing:
    def __init__(
        self,
        activity_service: ActivityService,      # Features layer
        account_service: AccountService,        # Features layer
        storage: StorageBackend,                # Atoms layer
        transcription: TranscriptionBackend,    # Atoms layer
        job_executor: JobExecutor               # Atoms layer
    ):
        # Thin orchestration - delegates to atoms and features
```

---

#### ✅ DEAL-61: Epic: UpdateApproval Workflow (molecules/workflows/)
**URL**: https://linear.app/dugsapps/issue/DEAL-61
**Labels**: epic, molecules, backend
**Effort**: 4-6 hours

**Dependencies**:
- ✅ DEAL-59: Job Executor
- ✅ DEAL-44: Update feature (Complete)
- ✅ DEAL-41: Account feature (Complete)
- ✅ DEAL-42: Activity feature (Complete)

**Description**: Orchestrate update approval process with cross-service coordination. Approves/rejects updates, applies changes to Account, logs Activities, maintains audit trail.

**Workflow Methods**:
1. `approve_update()` - Validate → approve → log activity
2. `reject_update()` - Validate → reject with reason → log activity
3. `bulk_approve()` - Process multiple updates transactionally
4. `apply_to_account()` - Apply approved field changes to Account

**File Structure**:
```
molecules/workflows/
├── __init__.py
├── update_approval.py
└── __tests__/
    ├── test_update_approval.py
    ├── test_bulk_operations.py
    └── test_state_transitions.py
```

**State Machine**:
```
pending → approved → applied
        ↘ rejected
```

---

### Phase 3: Organisms Layer (API Surface) - 8-10 hours

#### ✅ DEAL-62: Epic: Activity API Implementation
**URL**: https://linear.app/dugsapps/issue/DEAL-62
**Labels**: epic, organisms, backend
**Effort**: 5-6 hours
**Replaces**: DEAL-55

**Dependencies**:
- ✅ DEAL-60: ActivityProcessing Workflow
- ⚠️ DEAL-53: Auth API (for get_current_user)
- ⚠️ DEAL-54: Account API (for account validation)

**Description**: FastAPI endpoints for activity uploads and timeline retrieval. Thin HTTP controller delegating to ActivityProcessing workflow.

**Endpoints**:
- `POST /activities/voice` - Upload voice recording (streaming)
- `POST /activities/file` - Upload file/document (streaming)
- `POST /activities/text` - Paste text
- `GET /accounts/{id}/activities` - Timeline with filters & pagination

**File Structure**:
```
organisms/api/routers/
├── activities.py
└── __tests__/
    ├── test_activities_api.py
    ├── test_voice_upload.py
    ├── test_file_upload.py
    └── test_timeline.py
```

---

#### ✅ DEAL-63: Epic: Updates API Implementation
**URL**: https://linear.app/dugsapps/issue/DEAL-63
**Labels**: epic, organisms, backend
**Effort**: 3-4 hours
**Replaces**: DEAL-56

**Dependencies**:
- ✅ DEAL-61: UpdateApproval Workflow
- ⚠️ DEAL-53: Auth API (for get_current_user)
- ⚠️ DEAL-54: Account API (for account validation)

**Description**: FastAPI endpoints for AI update approval workflow. Thin HTTP controller delegating to UpdateApproval workflow.

**Endpoints**:
- `GET /updates` - List updates with filters & pagination
- `GET /updates/{id}` - Get update details
- `POST /updates/{id}/approve` - Approve update
- `POST /updates/{id}/reject` - Reject update with reason
- `POST /updates/approve-all` - Bulk approve

**File Structure**:
```
organisms/api/routers/
├── updates.py
└── __tests__/
    ├── test_updates_api.py
    ├── test_approval_flow.py
    ├── test_rejection_flow.py
    └── test_bulk_operations.py
```

---

## Dependency Graph

```
EXISTING (Complete):
├── DEAL-40: User feature (ActorPattern)
├── DEAL-41: Account feature (ActorPattern + EventPattern)
├── DEAL-42: Activity feature (BasePattern)
├── DEAL-43: Memory feature (BasePattern)
└── DEAL-44: Update feature (EventPattern)

IN PROGRESS:
├── DEAL-49: AccountEntity (In Review - 96.72% coverage)
├── DEAL-53: Auth API (Ready to implement)
└── DEAL-54: Account API (Blocked by DEAL-49)

Phase 1: Infrastructure Atoms (NEW)
├── DEAL-57: Storage Subsystem
├── DEAL-58: Transcription Subsystem
└── DEAL-59: Job Executor Atom
        ↓
Phase 2: Molecules (NEW)
├── DEAL-60: ActivityProcessing
│   └── Depends on: 57, 58, 59, 42, 41
└── DEAL-61: UpdateApproval
    └── Depends on: 59, 44, 41, 42
        ↓
Phase 3: Organisms (NEW)
├── DEAL-62: Activity API
│   └── Depends on: 60, 53, 54
└── DEAL-63: Updates API
    └── Depends on: 61, 53, 54
```

---

## Implementation Sequence

### Week 1: Foundation + Infrastructure

**Day 1-2**: Auth & Account APIs (Current Priority)
- ✅ Merge DEAL-49 (AccountEntity)
- Implement DEAL-53 (Auth API) - 3-4 hours
- Implement DEAL-54 (Account API) - 4-5 hours

**Day 3-4**: Infrastructure Atoms (Parallel Implementation)
- Implement DEAL-57 (Storage) - 6-8 hours
- Implement DEAL-58 (Transcription) - 4-6 hours (porting existing)
- Implement DEAL-59 (Job Executor) - 3-4 hours

**Deliverable**: Auth + Account APIs + Infrastructure atoms complete

---

### Week 2: Molecules + Organisms

**Day 5-6**: Workflow Orchestration
- Implement DEAL-60 (ActivityProcessing) - 6-8 hours
- Implement DEAL-61 (UpdateApproval) - 4-6 hours

**Day 7-8**: API Surface
- Implement DEAL-62 (Activity API) - 5-6 hours
- Implement DEAL-63 (Updates API) - 3-4 hours

**Deliverable**: Complete API surface with workflow orchestration

---

### Week 3: Integration & Deployment

**Day 9-10**: GPU & E2E Testing
- Deploy transcription service with GPU
- End-to-end testing
- Performance optimization
- Load testing

**Deliverable**: Production-ready system

---

## Updated Legacy Issues

### ✅ DEAL-55: Activity API (organism) - SUPERSEDED BY DEAL-62
**Status**: Superseded by DEAL-62
**Original Dependencies (Incorrect)**:
- ❌ DEAL-16: Listed as "ActivityProcessing workflow" (actually frontend routing)
- ❌ DEAL-19: Listed as "Auth API" (actually TypeScript types)

**Correct Dependencies**:
- ✅ DEAL-42: Activity feature (Complete)
- ✅ DEAL-60: ActivityProcessing Workflow (NEW)
- ✅ DEAL-53: Auth API

**Comment Added**: Dependency correction explaining the new epic and proper architecture.

---

### ✅ DEAL-56: Updates API (organism) - SUPERSEDED BY DEAL-63
**Status**: Superseded by DEAL-63
**Original Dependencies (Incorrect)**:
- ❌ DEAL-18: Listed as "UpdateApproval workflow" (actually frontend mock data)
- ❌ DEAL-19: Listed as "Auth API" (actually TypeScript types)

**Correct Dependencies**:
- ✅ DEAL-44: Update feature (Complete)
- ✅ DEAL-61: UpdateApproval Workflow (NEW)
- ✅ DEAL-53: Auth API

**Comment Added**: Dependency correction explaining the new epic and proper architecture.

---

## Total Effort Breakdown

| Phase | Epic | Hours | Status |
|-------|------|-------|--------|
| **Phase 1** | **Infrastructure Atoms** | **13-18** | ✅ Created |
| | DEAL-57: Storage | 6-8 | Ready |
| | DEAL-58: Transcription | 4-6 | Ready |
| | DEAL-59: Job Executor | 3-4 | Ready |
| **Phase 2** | **Molecules Layer** | **10-14** | ✅ Created |
| | DEAL-60: ActivityProcessing | 6-8 | Blocked by Phase 1 |
| | DEAL-61: UpdateApproval | 4-6 | Blocked by Phase 1 |
| **Phase 3** | **Organisms Layer** | **8-10** | ✅ Created |
| | DEAL-62: Activity API | 5-6 | Blocked by Phase 2 |
| | DEAL-63: Updates API | 3-4 | Blocked by Phase 2 |
| **TOTAL** | **7 Epics** | **36-47 hours** | **~5-6 days** |

---

## Architecture Compliance

### Atomic Architecture v2.1 Principles ✅

**✅ Unidirectional Dependencies**
- Phase 1 (Atoms) → Phase 2 (Molecules) → Phase 3 (Organisms)
- No upward or circular dependencies

**✅ Layer Isolation**
- Atoms: Infrastructure subsystems (Storage, Transcription, Jobs)
- Molecules: Workflow orchestration (ActivityProcessing, UpdateApproval)
- Organisms: HTTP API endpoints (thin controllers)

**✅ Feature Independence**
- Features (DEAL-40 to DEAL-44) are complete and isolated
- No cross-feature imports
- Molecules coordinate across features

**✅ Clean Boundaries**
- No business logic in models
- No business logic in organisms (delegated to molecules)
- Permissions checked at organism layer
- Workflows contain coordination logic only

---

## Infrastructure Setup

### Docker Compose Services

```yaml
services:
  postgres:
    image: postgres:16
    ports: ["5432:5432"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  minio:
    image: minio/minio:latest
    ports: ["9000:9000", "9001:9001"]
    command: server /data --console-address ":9001"

  app:
    build: .
    ports: ["8000:8000"]
    runtime: nvidia  # GPU support
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

### Makefile Targets

```makefile
# Services
make services-up-with-minio    # Start all services including MinIO
make minio-console             # Open MinIO web console

# Development
make test                      # Run all tests
make test-watch               # Watch mode
make lint                     # Ruff linting
make typecheck                # MyPy type checking

# Database
make db-shell                 # PostgreSQL CLI
make redis-cli                # Redis CLI
```

---

## Testing Strategy

### Coverage Requirements
- **Atoms**: ≥80% (framework minimum)
- **Molecules**: ≥90% (complex orchestration)
- **Organisms**: ≥90% (user-facing APIs)

### Test Categories
1. **Unit Tests** (Features Layer)
   - Mock all external dependencies
   - Test service methods in isolation

2. **Integration Tests** (Molecules Layer)
   - Mock external backends (storage, transcription)
   - Test workflow orchestration
   - Test cross-service coordination

3. **End-to-End Tests** (Organisms Layer)
   - Real HTTP requests via TestClient
   - Real database (PostgreSQL test DB)
   - Mock expensive operations (GPU transcription)
   - Test full request → response cycle

4. **Performance Tests**
   - Large file uploads (100MB+)
   - Concurrent transcriptions (GPU limits)
   - Bulk operations (100+ updates)
   - Timeline queries (1000+ activities)

---

## Risk Mitigation

### ⚠️ Risk 1: Async Transcription Complexity
**Mitigation**: Return immediately with "processing" status, client polls for completion

### ⚠️ Risk 2: GPU Resource Management
**Mitigation**: Semaphore limits concurrent jobs, queue overflow handling

### ⚠️ Risk 3: Large File Uploads
**Mitigation**: FastAPI streaming uploads, MinIO streaming, chunk processing

### ⚠️ Risk 4: MinIO Failure Handling
**Mitigation**: Graceful degradation to local storage, retry queue

### ⚠️ Risk 5: Database Session Management
**Mitigation**: `get_db_session()` context manager for background jobs

---

## Success Metrics

### Phase 1: Infrastructure Atoms
- ✅ All 3 atoms implemented with 80%+ coverage
- ✅ MinIO running in Docker with web console
- ✅ WhisperX transcribing with GPU acceleration
- ✅ Job executor handling concurrent tasks

### Phase 2: Molecules
- ✅ ActivityProcessing handles voice/file/text
- ✅ UpdateApproval coordinates cross-service logic
- ✅ Speaker diarization working in transcripts
- ✅ Audit trail via Activity logging

### Phase 3: Organisms
- ✅ All API endpoints functional
- ✅ Authentication & permissions working
- ✅ Streaming uploads for large files
- ✅ Timeline queries with pagination

### Overall
- ✅ Complete API surface (Auth, Account, Activity, Updates)
- ✅ Full architecture compliance (atoms → molecules → organisms)
- ✅ 90%+ test coverage across all layers
- ✅ Production-ready deployment (GPU + MinIO + PostgreSQL)

---

## Next Steps

### Immediate (Today)
1. ✅ **Created 7 epics in Linear** with proper structure
2. ✅ **Added detailed descriptions** to all epics
3. ✅ **Applied labels** (epic, atoms/molecules/organisms, backend, infrastructure)
4. ✅ **Updated DEAL-55 and DEAL-56** with dependency corrections

### This Week
5. Merge DEAL-49 (AccountEntity)
6. Implement DEAL-53 (Auth API)
7. Implement DEAL-54 (Account API)
8. Start Phase 1: Infrastructure atoms (DEAL-57, 58, 59)

### Next Week
9. Complete Phase 2: Molecules (DEAL-60, 61)
10. Complete Phase 3: Organisms (DEAL-62, 63)

### Week 3
11. Deploy GPU transcription service
12. End-to-end testing and production rollout

---

## Related Documentation

- **Architecture Analysis**: `ARCHITECTURE-MOLECULES-STORAGE-TRANSCRIPTION.md`
- **Field Abstraction Guide**: `FIELD_ABSTRACTION.md`
- **Pattern Stack Documentation**: `CLAUDE.md`
- **Testing Framework**: `pattern_stack/__tests__/README.md`

---

## Project Status

**Created**: 2025-11-09
**Status**: ✅ **Planning Complete - Ready for Implementation**
**Total Issues**: 7 epics created, 2 legacy issues updated
**Total Effort**: 36-47 hours (~5-6 days)
**Team**: DEAL (Sales Patterns)

---

**For Questions**: Reference this document when tracking project progress, reviewing epic dependencies, or planning implementation sprints.
