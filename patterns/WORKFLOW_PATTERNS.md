---
tags: [patterns, workflows, orchestration, molecular-contexts]
aliases: ["Workflow Patterns", "Orchestration Patterns", "Public Private Workflows"]
created: 2024-01-02
---

# Workflow Patterns

> [!info] Pattern Overview
> Workflows orchestrate multi-step processes across features. This guide covers workflow types, visibility patterns, and best practices for building maintainable orchestration logic.

## Core Concepts

### What is a Workflow?

A workflow is a class that:
- Orchestrates multiple feature services
- Manages multi-step processes
- Handles long-running operations
- Maintains process state
- Publishes progress events

### Workflow vs Service

| Aspect | Service (Feature Layer) | Workflow (Molecule Layer) |
|--------|------------------------|--------------------------|
| **Purpose** | Business logic | Process orchestration |
| **Scope** | Single domain | Cross-domain |
| **Dependencies** | DB only (usually) | Multiple services |
| **Location** | `features/*/service.py` | `molecules/*/workflows/` |
| **State** | Entity state | Process state |

## Workflow Types

### 1. Private Workflows

Internal to a molecular context, can change without notice.

```python
# molecules/catalog_context/workflows/quick_sync.py
class QuickSyncWorkflow:
    """Private workflow - internal to catalog context.
    
    Used by API facades for immediate operations.
    Can be refactored without external impact.
    """
    
    async def execute(self, db: AsyncSession, entity_id: UUID) -> None:
        """Quick sync after entity changes."""
        # Simple, focused, internal
        service = MetricService(db)
        metric = await service.get(entity_id)
        
        if metric.needs_sync:
            await self._sync_single_metric(metric)
```

**Characteristics:**
- No versioning needed
- Can change implementation freely
- Used by facades in same context
- Not exposed externally

### 2. Public Workflows

Exposed through workflow facades, stable interfaces.

```python
# molecules/catalog_context/workflows/public/full_refresh.py
class FullCatalogRefreshWorkflow:
    """Public workflow - exposed via facade.
    
    Stable interface for external consumption.
    Changes require versioning consideration.
    """
    
    async def execute(
        self,
        db: AsyncSession,
        organization_id: UUID,
        options: RefreshOptions
    ) -> RefreshResult:
        """Full catalog refresh with progress tracking."""
        # Complex, documented, versioned
        # Implementation...
```

**Characteristics:**
- Stable interface (breaking changes need versioning)
- Comprehensive documentation
- Exposed via workflow facade
- Used across contexts

### 3. Saga Workflows

Distributed transactions with compensation logic.

```python
# molecules/billing_context/workflows/public/subscription_upgrade.py
class SubscriptionUpgradeWorkflow:
    """Saga workflow for subscription upgrades.
    
    Handles distributed transaction with rollback.
    """
    
    async def execute(
        self,
        db: AsyncSession,
        subscription_id: UUID,
        new_plan_id: UUID
    ) -> UpgradeResult:
        """Upgrade subscription with saga pattern."""
        steps_completed = []
        
        try:
            # Step 1: Validate upgrade path
            await self._validate_upgrade(db, subscription_id, new_plan_id)
            steps_completed.append("validate")
            
            # Step 2: Calculate proration
            proration = await self._calculate_proration(db, subscription_id)
            steps_completed.append("proration")
            
            # Step 3: Charge payment method
            charge = await self._charge_card(db, subscription_id, proration)
            steps_completed.append("payment")
            
            # Step 4: Update subscription
            await self._update_subscription(db, subscription_id, new_plan_id)
            steps_completed.append("update")
            
            # Step 5: Send notifications
            await self._notify_upgrade(db, subscription_id)
            
            return UpgradeResult(success=True, charge_id=charge.id)
            
        except Exception as e:
            # Compensate in reverse order
            await self._compensate(db, steps_completed, subscription_id)
            raise WorkflowError(f"Upgrade failed: {e}")
    
    async def _compensate(
        self,
        db: AsyncSession,
        steps: List[str],
        subscription_id: UUID
    ):
        """Rollback completed steps."""
        if "update" in steps:
            await self._revert_subscription(db, subscription_id)
        if "payment" in steps:
            await self._refund_charge(db, subscription_id)
        # etc...
```

### 4. Batch Workflows

Process multiple entities efficiently.

```python
# molecules/sync_context/workflows/public/batch_sync.py
class BatchSyncWorkflow:
    """Batch workflow for efficient multi-entity processing."""
    
    def __init__(self, batch_size: int = 100):
        self.batch_size = batch_size
    
    async def execute(
        self,
        db: AsyncSession,
        entity_ids: List[UUID]
    ) -> BatchResult:
        """Process entities in batches."""
        total = len(entity_ids)
        processed = 0
        errors = []
        
        # Process in batches
        for i in range(0, total, self.batch_size):
            batch = entity_ids[i:i + self.batch_size]
            
            try:
                await self._process_batch(db, batch)
                processed += len(batch)
                
                # Publish progress
                await publish_batch_progress(
                    processed=processed,
                    total=total,
                    percentage=(processed / total) * 100
                )
                
            except Exception as e:
                errors.extend([
                    {"entity_id": eid, "error": str(e)}
                    for eid in batch
                ])
        
        return BatchResult(
            total=total,
            processed=processed,
            errors=errors
        )
```

## Implementation Patterns

### Base Workflow Class

```python
# molecules/common/workflow_base.py
from abc import ABC, abstractmethod
from typing import TypeVar, Generic
from uuid import UUID
import structlog

T = TypeVar('T')  # Result type

class WorkflowBase(ABC, Generic[T]):
    """Base class for all workflows."""
    
    def __init__(self):
        self.logger = structlog.get_logger(self.__class__.__name__)
        self.workflow_id = UUID()  # Unique execution ID
    
    @abstractmethod
    async def execute(self, db: AsyncSession, **kwargs) -> T:
        """Execute the workflow."""
        pass
    
    async def _publish_started(self, **context):
        """Publish workflow started event."""
        await publish_workflow_started(
            workflow_id=self.workflow_id,
            workflow_type=self.__class__.__name__,
            context=context
        )
    
    async def _publish_completed(self, result: T, **context):
        """Publish workflow completed event."""
        await publish_workflow_completed(
            workflow_id=self.workflow_id,
            workflow_type=self.__class__.__name__,
            result=result,
            context=context
        )
    
    async def _publish_failed(self, error: Exception, **context):
        """Publish workflow failed event."""
        await publish_workflow_failed(
            workflow_id=self.workflow_id,
            workflow_type=self.__class__.__name__,
            error=str(error),
            context=context
        )
```

### Workflow with State Management

```python
# molecules/reporting_context/workflows/report_generation.py
from enum import Enum
from datetime import datetime

class ReportStatus(Enum):
    PENDING = "pending"
    GATHERING = "gathering"
    PROCESSING = "processing"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"

class ReportGenerationWorkflow(WorkflowBase[Report]):
    """Stateful workflow for report generation."""
    
    async def execute(
        self,
        db: AsyncSession,
        report_request: ReportRequest
    ) -> Report:
        """Generate report with state tracking."""
        # Create report record
        report = await self._create_report(db, report_request)
        
        try:
            # Update state: Gathering
            await self._update_status(db, report.id, ReportStatus.GATHERING)
            data = await self._gather_data(db, report_request)
            
            # Update state: Processing
            await self._update_status(db, report.id, ReportStatus.PROCESSING)
            processed = await self._process_data(data, report_request)
            
            # Update state: Generating
            await self._update_status(db, report.id, ReportStatus.GENERATING)
            file_url = await self._generate_file(processed, report_request.format)
            
            # Update state: Completed
            await self._finalize_report(db, report.id, file_url)
            
            return report
            
        except Exception as e:
            await self._update_status(
                db, 
                report.id, 
                ReportStatus.FAILED,
                error=str(e)
            )
            raise
```

### Workflow with External Dependencies

```python
# molecules/sync_context/workflows/external_sync.py
class ExternalSyncWorkflow(WorkflowBase[SyncResult]):
    """Workflow with external service dependencies."""
    
    def __init__(self):
        super().__init__()
        # Get external clients via DI
        self.dbt_client = get_dbt_client()
        self.cache = get_redis_client()
    
    async def execute(
        self,
        db: AsyncSession,
        project_id: UUID
    ) -> SyncResult:
        """Sync with external services."""
        # Check cache first
        cache_key = f"sync:{project_id}"
        cached = await self.cache.get(cache_key)
        if cached:
            return SyncResult.parse_raw(cached)
        
        # Fetch from external
        try:
            metrics = await self.dbt_client.fetch_metrics(project_id)
            models = await self.dbt_client.fetch_models(project_id)
            
            # Process and store
            result = await self._process_sync_data(
                db, 
                project_id,
                metrics,
                models
            )
            
            # Cache result
            await self.cache.set(
                cache_key,
                result.json(),
                ex=300  # 5 minutes
            )
            
            return result
            
        except ExternalAPIError as e:
            self.logger.error("External sync failed", error=str(e))
            raise WorkflowError("Unable to sync from external source")
```

## Workflow Facade Pattern

### Exposing Public Workflows

```python
# molecules/catalog_context/workflow_facade.py
from typing import Dict, Type
from .workflows.public import (
    FullCatalogRefreshWorkflow,
    IncrementalSyncWorkflow,
    LineageCalculationWorkflow
)

class CatalogWorkflows:
    """Public workflow facade for catalog operations."""
    
    # Registry of public workflows
    _workflows: Dict[str, Type[WorkflowBase]] = {
        "full_refresh": FullCatalogRefreshWorkflow,
        "incremental_sync": IncrementalSyncWorkflow,
        "lineage_calc": LineageCalculationWorkflow
    }
    
    @classmethod
    async def refresh_full_catalog(
        cls,
        db: AsyncSession,
        organization_id: UUID,
        user: User,
        options: RefreshOptions | None = None
    ) -> RefreshResult:
        """Execute full catalog refresh."""
        # Permission check
        if not user.has_permission("execute:catalog_refresh"):
            raise PermissionError("Cannot execute catalog refresh")
        
        # Execute workflow
        workflow = cls._workflows["full_refresh"]()
        return await workflow.execute(
            db=db,
            organization_id=organization_id,
            initiated_by=user.id,
            options=options or RefreshOptions()
        )
    
    @classmethod
    async def sync_incremental(
        cls,
        db: AsyncSession,
        project_id: UUID,
        user: User,
        since: datetime | None = None
    ) -> SyncResult:
        """Execute incremental sync."""
        # Verify project access
        await cls._verify_project_access(db, project_id, user)
        
        # Execute workflow
        workflow = cls._workflows["incremental_sync"]()
        return await workflow.execute(
            db=db,
            project_id=project_id,
            since=since or datetime.utcnow() - timedelta(hours=1)
        )
```

### Using Private Workflows in API Facades

```python
# molecules/catalog_context/api_facade.py
from .workflows import QuickSyncWorkflow, ValidationWorkflow

class CatalogAPI:
    """API facade using private workflows."""
    
    async def create_metric_with_validation(
        self,
        db: AsyncSession,
        data: MetricCreate,
        user: User
    ) -> MetricResponse:
        """Create metric with validation workflow."""
        # Use private validation workflow
        validation_workflow = ValidationWorkflow()
        validation_result = await validation_workflow.execute(
            db=db,
            metric_data=data,
            organization_id=user.organization_id
        )
        
        if not validation_result.is_valid:
            raise ValidationError(validation_result.errors)
        
        # Create metric
        service = MetricService(db)
        metric = await service.create(data)
        
        # Use private sync workflow
        sync_workflow = QuickSyncWorkflow()
        await sync_workflow.execute(db, metric.id)
        
        return MetricResponse.model_validate(metric)
```

## Event Publishing in Workflows

### Standard Event Pattern

```python
class DataProcessingWorkflow(WorkflowBase[ProcessResult]):
    """Workflow with comprehensive event publishing."""
    
    async def execute(
        self,
        db: AsyncSession,
        dataset_id: UUID
    ) -> ProcessResult:
        """Process dataset with event tracking."""
        # Publish start event
        await self._publish_started(dataset_id=dataset_id)
        
        try:
            # Step 1: Validation
            await publish_processing_step(
                workflow_id=self.workflow_id,
                step="validation",
                status="started"
            )
            
            validation = await self._validate_dataset(db, dataset_id)
            
            await publish_processing_step(
                workflow_id=self.workflow_id,
                step="validation",
                status="completed",
                details={"records": validation.record_count}
            )
            
            # Step 2: Processing
            await publish_processing_step(
                workflow_id=self.workflow_id,
                step="processing",
                status="started"
            )
            
            result = await self._process_dataset(db, dataset_id)
            
            # Publish completion
            await self._publish_completed(
                result,
                dataset_id=dataset_id,
                duration=result.duration_seconds
            )
            
            return result
            
        except Exception as e:
            await self._publish_failed(e, dataset_id=dataset_id)
            raise
```

## Testing Workflows

### Unit Testing Private Workflows

```python
# molecules/catalog_context/tests/test_workflows.py
import pytest
from unittest.mock import Mock, patch, AsyncMock

@pytest.mark.asyncio
async def test_quick_sync_workflow(db_session):
    """Test private workflow logic."""
    workflow = QuickSyncWorkflow()
    
    # Mock external dependencies
    with patch("app.atoms.events.publish_sync_started") as mock_event:
        # Create test data
        metric = await create_test_metric(db_session)
        
        # Execute workflow
        await workflow.execute(db_session, metric.id)
        
        # Verify behavior
        mock_event.assert_called_once()
        
        # Verify metric was synced
        updated = await get_metric(db_session, metric.id)
        assert updated.last_synced_at is not None
```

### Integration Testing Public Workflows

```python
@pytest.mark.asyncio
async def test_full_catalog_refresh(db_session, test_user):
    """Test public workflow through facade."""
    # Setup test data
    org = await create_test_organization(db_session)
    project = await create_test_project(db_session, org.id)
    
    # Mock external services
    with patch("app.molecules.sync_context.get_dbt_client") as mock_dbt:
        mock_dbt.return_value.fetch_metrics = AsyncMock(
            return_value=[{"name": "revenue", "sql": "sum(amount)"}]
        )
        
        # Execute workflow via facade
        result = await CatalogWorkflows.refresh_full_catalog(
            db=db_session,
            organization_id=org.id,
            user=test_user
        )
        
        # Verify result
        assert result.status == "completed"
        assert result.projects_synced == 1
```

### Testing Workflow State

```python
@pytest.mark.asyncio
async def test_workflow_state_transitions(db_session):
    """Test workflow state management."""
    workflow = ReportGenerationWorkflow()
    
    # Track state changes
    state_changes = []
    
    async def track_state(db, report_id, status, **kwargs):
        state_changes.append(status)
    
    workflow._update_status = track_state
    
    # Execute workflow
    request = ReportRequest(type="monthly", format="pdf")
    await workflow.execute(db_session, request)
    
    # Verify state transitions
    expected = [
        ReportStatus.GATHERING,
        ReportStatus.PROCESSING,
        ReportStatus.GENERATING,
        ReportStatus.COMPLETED
    ]
    assert state_changes == expected
```

## Best Practices

### Do's ✅

1. **Keep workflows focused** - One workflow, one process
2. **Use events liberally** - Track progress and state
3. **Handle failures gracefully** - Always have rollback strategy
4. **Make public interfaces stable** - Version if needed
5. **Test state transitions** - Ensure correct flow
6. **Document complex workflows** - Include sequence diagrams

### Don'ts ❌

1. **Don't put business logic in workflows** - Use services
2. **Don't expose private workflows** - Use facades
3. **Don't ignore idempotency** - Workflows may retry
4. **Don't forget error handling** - Every step can fail
5. **Don't make workflows too generic** - Specific is better

## Workflow Patterns by Use Case

### Synchronization Workflows

```python
class SynchronizationWorkflow(WorkflowBase[SyncResult]):
    """Pattern for external data synchronization."""
    
    async def execute(self, db: AsyncSession, source_id: UUID) -> SyncResult:
        # 1. Fetch from external
        # 2. Diff with current state
        # 3. Apply changes
        # 4. Publish events
        # 5. Update sync metadata
```

### ETL Workflows

```python
class ETLWorkflow(WorkflowBase[TransformResult]):
    """Pattern for Extract-Transform-Load processes."""
    
    async def execute(self, db: AsyncSession, job_config: ETLConfig) -> TransformResult:
        # 1. Extract from sources
        # 2. Validate data
        # 3. Transform according to rules
        # 4. Load to destination
        # 5. Verify integrity
```

### Notification Workflows

```python
class NotificationWorkflow(WorkflowBase[NotificationResult]):
    """Pattern for multi-channel notifications."""
    
    async def execute(self, db: AsyncSession, event: Event) -> NotificationResult:
        # 1. Determine recipients
        # 2. Check preferences
        # 3. Render templates
        # 4. Send via channels
        # 5. Track delivery
```

## Summary

Workflows in the Molecular layer:
- **Orchestrate** multiple features
- **Manage** multi-step processes
- **Track** state and progress
- **Publish** events for visibility
- **Separate** public from private

Combined with Molecular Contexts, workflows become organized, discoverable, and maintainable as your system grows from monolith to microservices.