# Cross-Feature Relationships Pattern

How to handle relationships between features without violating the "no cross-feature imports" rule.

## The Problem

Features need to reference each other, but can't import from each other:

```python
# ❌ This is forbidden!
# features/projects/models.py
from features.users.models import User  # NO!

class Project(Base):
    owner = relationship(User)  # Can't do this!
```

## Solution 1: Foreign Keys Without Relationships (Recommended)

The simplest approach - use foreign keys without SQLAlchemy relationships:

```python
# features/projects/models.py
class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID, primary_key=True)
    name = Column(String, nullable=False)
    # Just the foreign key, no relationship
    owner_id = Column(UUID, ForeignKey("users.id"), nullable=False)
    organization_id = Column(UUID, ForeignKey("organizations.id"))

# features/projects/schemas/output.py
class ProjectResponse(BaseModel):
    id: UUID
    name: str
    owner_id: UUID  # Just the ID
    organization_id: UUID
    
    # Enriched data added at molecule layer
    owner_name: str | None = None
    owner_email: str | None = None
```

Then enrich data in the molecules layer:

```python
# molecules/apis/project_api.py
class ProjectAPI:
    async def get_with_owner(self, db, project_id, user):
        # Get project from its service
        project_service = ProjectService(db)
        project = await project_service.get(project_id)
        
        # Get owner from user service
        user_service = UserService(db)
        owner = await user_service.get(project.owner_id)
        
        # Combine data
        return ProjectWithOwnerResponse(
            id=project.id,
            name=project.name,
            owner_id=project.owner_id,
            owner_name=owner.name,
            owner_email=owner.email
        )
```

## Solution 2: Shared Reference Types in Atoms

For commonly referenced entities, create reference types in atoms:

```python
# atoms/types/references.py
from pydantic import BaseModel
from uuid import UUID

class UserReference(BaseModel):
    """Minimal user data for cross-feature references."""
    id: UUID
    email: str
    name: str

class OrganizationReference(BaseModel):
    """Minimal org data for cross-feature references."""
    id: UUID
    name: str
    slug: str

# features/projects/schemas/output.py
from app.atoms.types.references import UserReference

class ProjectDetailResponse(BaseModel):
    id: UUID
    name: str
    owner: UserReference  # Using shared type
    created_at: datetime
```

## Solution 3: Generic Relationships (When Needed)

For truly generic relationships (like comments on any entity):

```python
# features/comments/models.py
class Comment(Base):
    __tablename__ = "comments"
    
    id = Column(UUID, primary_key=True)
    content = Column(Text, nullable=False)
    
    # Generic relationship
    entity_type = Column(String, nullable=False)  # 'project', 'task', etc.
    entity_id = Column(UUID, nullable=False)
    
    # Index for performance
    __table_args__ = (
        Index('ix_comment_entity', 'entity_type', 'entity_id'),
    )

# features/comments/service.py
class CommentService:
    async def get_entity_comments(
        self, 
        entity_type: str, 
        entity_id: UUID
    ) -> List[Comment]:
        stmt = select(Comment).where(
            Comment.entity_type == entity_type,
            Comment.entity_id == entity_id
        ).order_by(Comment.created_at)
        
        result = await self.db.execute(stmt)
        return result.scalars().all()
```

## Solution 4: Event-Driven Synchronization

For read-heavy relationships, maintain denormalized data via events:

```python
# features/projects/models.py
class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID, primary_key=True)
    name = Column(String)
    owner_id = Column(UUID, nullable=False)
    
    # Denormalized data maintained via events
    owner_name = Column(String)  # Updated via events
    owner_email = Column(String)  # Updated via events

# Handle user updates via events
@event_handler("user.updated")
async def handle_user_updated(event: Event):
    user_id = event.data["user_id"]
    new_name = event.data.get("name")
    new_email = event.data.get("email")
    
    # Update denormalized data
    if new_name or new_email:
        await project_service.update_owner_info(
            user_id, new_name, new_email
        )
```

## Solution 5: Molecules Layer Relationships

Define rich relationships at the molecules layer:

```python
# molecules/apis/project_api.py
class ProjectAPI:
    async def get_project_details(self, db, project_id, user):
        """Get project with all related data."""
        # Parallel fetch for performance
        project_task = self._get_project(db, project_id)
        members_task = self._get_members(db, project_id)
        metrics_task = self._get_metrics(db, project_id)
        
        project, members, metrics = await asyncio.gather(
            project_task, members_task, metrics_task
        )
        
        return ProjectDetailsResponse(
            project=project,
            members=members,
            metrics=metrics,
            stats=await self._calculate_stats(project, metrics)
        )
```

## Best Practices

### 1. Keep It Simple
Start with foreign keys only. Add complexity only when needed.

### 2. Think in APIs
If features were microservices, how would they communicate? That's your pattern.

### 3. Avoid Over-Engineering
```python
# ❌ Over-engineered
class GenericRelationship(Base):
    source_type = Column(String)
    source_id = Column(UUID)
    target_type = Column(String)
    target_id = Column(UUID)
    relationship_type = Column(String)

# ✅ Simple and clear
class ProjectMember(Base):
    project_id = Column(UUID, ForeignKey("projects.id"))
    user_id = Column(UUID, ForeignKey("users.id"))
    role = Column(String)
```

### 4. Document Relationships
```python
class Project(Base):
    """
    Project entity.
    
    Relationships:
    - owner_id: References users.id
    - organization_id: References organizations.id
    - Has many: project_members, metrics, tables
    """
    __tablename__ = "projects"
```

## Common Scenarios

### Many-to-Many Relationships

Create a dedicated feature for the relationship:

```python
# features/project_members/models.py
class ProjectMember(Base):
    """Dedicated feature for project-user relationships."""
    __tablename__ = "project_members"
    
    project_id = Column(UUID, ForeignKey("projects.id"), primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"), primary_key=True)
    role = Column(String, nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow)

# features/project_members/service.py
class ProjectMemberService:
    async def add_member(self, project_id, user_id, role):
        # Business logic for adding members
        
    async def get_project_members(self, project_id):
        # Return list of user IDs and roles
        
    async def get_user_projects(self, user_id):
        # Return list of project IDs and roles
```

### Hierarchical Relationships

For self-referential relationships (like org hierarchies):

```python
# features/organizations/models.py
class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(UUID, primary_key=True)
    name = Column(String)
    parent_id = Column(UUID, ForeignKey("organizations.id"))
    
    # This is OK - same feature!
    children = relationship("Organization", backref="parent")
```

### Polymorphic Relationships

When truly needed, use discriminators:

```python
# features/activities/models.py
class Activity(Base):
    """Track any entity's activities."""
    __tablename__ = "activities"
    
    id = Column(UUID, primary_key=True)
    action = Column(String)  # 'created', 'updated', etc.
    
    # Polymorphic reference
    entity_type = Column(String)  # 'project', 'user', etc.
    entity_id = Column(UUID)
    
    # Actor who performed the action
    actor_id = Column(UUID, ForeignKey("users.id"))
    
    # Indexes for performance
    __table_args__ = (
        Index('ix_activity_entity', 'entity_type', 'entity_id'),
        Index('ix_activity_actor', 'actor_id'),
    )
```

## Migration Strategy

If you have existing relationships:

1. **Phase 1**: Remove SQLAlchemy relationships, keep foreign keys
2. **Phase 2**: Add enrichment logic in molecules layer
3. **Phase 3**: Optimize with denormalization if needed
4. **Phase 4**: Add caching for frequently accessed relationships

## Summary

The key insight: **treat features like microservices** even in a monolith. This forces you to think about:
- Clear API boundaries
- Data ownership
- Async communication
- Eventual consistency

This prepares you for actual microservices later while keeping things simple now.