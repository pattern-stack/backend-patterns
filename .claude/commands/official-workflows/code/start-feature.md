# Start Feature Workflow

Use this command to begin implementing a feature with proper setup.

## Quick Start
```
/start-feature BACK-123
```

## Pre-Implementation Checklist

Before coding, the workflow will verify:

1. **Ticket Review**
   - [ ] Ticket is assigned to you
   - [ ] Dependencies are complete
   - [ ] Acceptance criteria is clear
   - [ ] Architecture guidance understood

2. **Environment Setup**
   - [ ] On correct git branch
   - [ ] Dependencies installed
   - [ ] Tests passing
   - [ ] Dev server running

3. **Architecture Alignment**
   - [ ] Know which layer(s) involved
   - [ ] Understand import rules
   - [ ] Have pattern reference
   - [ ] Know test strategy

## Feature Implementation Flow

### 1. Create Feature Branch
```bash
# Workflow creates branch automatically
git checkout -b feature/BACK-123-upload-endpoint

# Branch naming convention:
# feature/[TICKET-ID]-[brief-description]
# bugfix/[TICKET-ID]-[brief-description]  
# chore/[TICKET-ID]-[brief-description]
```

### 2. Scaffold Structure
Based on ticket, creates initial files:

```
For "Implement Podcast domain object":

Created:
✅ app/features/podcast/
✅ app/features/podcast/__init__.py
✅ app/features/podcast/models.py
✅ app/features/podcast/podcast.py
✅ app/features/podcast/schemas/
✅ app/features/podcast/schemas/__init__.py
✅ app/features/podcast/schemas/input.py
✅ app/features/podcast/schemas/output.py
✅ app/__tests__/features/podcast/
✅ app/__tests__/features/podcast/test_podcast.py
```

### 3. Generate Boilerplate

#### Domain Object Template
```python
# app/features/podcast/podcast.py
"""Podcast domain object implementation."""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.atoms.storage import StorageClient
from app.features.podcast.models import PodcastModel
from app.features.podcast.schemas.input import PodcastCreate


class Podcast:
    """I am the Podcast domain object. I know everything about being a podcast."""
    
    def __init__(self):
        """Initialize podcast domain object."""
        # TODO: Initialize dependencies
        pass
    
    async def create(
        self,
        db: AsyncSession,
        podcast_data: PodcastCreate,
        user_id: UUID
    ) -> PodcastModel:
        """Create a new podcast.
        
        Args:
            db: Database session
            podcast_data: Podcast creation data
            user_id: ID of user creating podcast
            
        Returns:
            Created podcast model
            
        Raises:
            # TODO: Document exceptions
        """
        # TODO: Implement
        raise NotImplementedError("Implement podcast creation")
```

#### Test Template
```python
# app/__tests__/features/podcast/test_podcast.py
"""Tests for podcast domain object."""

import pytest
from uuid import uuid4

from app.features.podcast.podcast import Podcast
from app.features.podcast.schemas.input import PodcastCreate


class TestPodcast:
    """Test podcast domain object."""
    
    @pytest.fixture
    def podcast_domain(self):
        """Create podcast domain instance."""
        return Podcast()
    
    @pytest.fixture
    def sample_podcast_data(self):
        """Create sample podcast data."""
        return PodcastCreate(
            title="Test Episode",
            # TODO: Add required fields
        )
    
    async def test_create_podcast(
        self,
        podcast_domain: Podcast,
        sample_podcast_data: PodcastCreate,
        db_session,
    ):
        """Test creating a podcast."""
        # Arrange
        user_id = uuid4()
        
        # Act
        podcast = await podcast_domain.create(
            db_session,
            sample_podcast_data,
            user_id
        )
        
        # Assert
        assert podcast.id is not None
        assert podcast.title == sample_podcast_data.title
        # TODO: Add more assertions
```

### 4. TDD Workflow Integration

```
Starting TDD workflow for BACK-123...

Step 1: Write failing test
- Created: test_create_podcast
- Running: pytest app/__tests__/features/podcast/test_podcast.py::TestPodcast::test_create_podcast
- Result: ❌ FAILED (NotImplementedError)

Step 2: Implement minimum code
- Ready to implement in app/features/podcast/podcast.py
- Tip: Make test pass with simplest solution

Step 3: Run test again
[Automatically runs after save]
```

### 5. Development Loop

The workflow monitors your progress:

```
Feature Progress: BACK-123
├── ✅ Branch created
├── ✅ Files scaffolded  
├── 🔄 Tests written (1 passing, 3 pending)
├── 🔄 Implementation (60% complete)
├── ⏳ Documentation
└── ⏳ PR ready

Next: Implement Podcast.generate_transcript method
Hint: Check atoms/transcription/whisper.py for integration
```

## Interactive Development

### Code Suggestions
```
Working on: Podcast.create method

Detected pattern needs:
1. Storage integration for file upload
2. Database model creation
3. Event emission for processing

Show example? (yes/no/skip)
```

### Architecture Validation
```
⚠️ Architecture Warning:
You're importing from molecules layer in features layer

Violation: from app.molecules.apis.podcast_api import PodcastAPI
Fix: Remove import - features shouldn't know about molecules

Auto-fix? (yes/no/explain)
```

### Progress Tracking
```
Session Summary:
- Time: 2h 15m
- Files Modified: 8
- Tests Written: 5
- Tests Passing: 5/5
- Coverage: 87%

Ready to commit? (yes/continue/break)
```

## Feature Patterns

### Pattern 1: Domain Object
```
1. Create model (pure data)
2. Create schemas (input/output)
3. Create domain object (behavior)
4. Write tests for each method
5. Implement methods one by one
```

### Pattern 2: API Endpoint
```
1. Define schema contracts
2. Create endpoint shell
3. Write integration test
4. Implement business logic
5. Add error handling
```

### Pattern 3: Worker Task
```
1. Define task interface
2. Create task shell
3. Write unit test
4. Implement processing
5. Add monitoring
```

## Commit Workflow

When ready to commit:

```
Feature BACK-123 ready for commit.

Changes summary:
- Added: Podcast domain object with create/update/delete
- Added: Comprehensive test suite (95% coverage)
- Added: Input/output schemas

Suggested commit message:
────────────────────────────
feat(podcast): implement podcast domain object

- Add PodcastModel with media path tracking
- Create Podcast domain object with CRUD operations  
- Add input/output schemas with validation
- Include comprehensive test coverage (95%)

Resolves: BACK-123
────────────────────────────

Use this message? (yes/edit/custom)
```

## Common Workflows

### Add Method to Existing Domain
```
/start-feature BACK-124 --add-method

Adding method to: Podcast
Method name: apply_edits
Creates:
- Test stub in test_podcast.py
- Method signature in podcast.py
- TODO comments for implementation
```

### Create API Endpoint
```
/start-feature BACK-130 --api-endpoint

Creates:
- Router file
- Schema definitions
- Integration test
- OpenAPI docs stub
```

### Bug Fix
```
/start-feature BACK-140 --bugfix

Creates:
- Regression test reproducing bug
- Minimal fix location
- Verification steps
```

## Best Practices

### DO:
- ✅ Start with tests
- ✅ Implement incrementally
- ✅ Check architecture frequently
- ✅ Commit often
- ✅ Keep PRs focused

### DON'T:
- ❌ Skip test-first approach
- ❌ Implement outside ticket scope
- ❌ Mix refactoring with features
- ❌ Ignore architecture warnings
- ❌ Leave TODOs uncommitted

## Keyboard Shortcuts

During development:
- `Ctrl+T`: Run tests for current file
- `Ctrl+A`: Check architecture compliance
- `Ctrl+S`: Save and run tests
- `Ctrl+P`: Show progress summary

## Ready to Start?

Type `/start-feature BACK-123` to begin implementing your feature!