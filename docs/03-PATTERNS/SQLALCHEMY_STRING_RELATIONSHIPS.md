# SQLAlchemy String Relationships Pattern

How to use string references for cross-feature relationships while maintaining the no-import rule.

## The Solution: String References Work!

SQLAlchemy fully supports string references for relationships. This lets us maintain relationships without imports:

```python
# features/projects/models.py
from sqlalchemy.orm import relationship

class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID, primary_key=True)
    name = Column(String)
    owner_id = Column(UUID, ForeignKey("users.id"))
    
    # String reference - no import needed!
    owner = relationship("User", back_populates="owned_projects")
    
    # Many-to-many with string reference
    members = relationship(
        "User",
        secondary="project_members",
        back_populates="member_projects"
    )
```

```python
# features/users/models.py
class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID, primary_key=True)
    email = Column(String)
    
    # String references work both ways
    owned_projects = relationship("Project", back_populates="owner")
    member_projects = relationship(
        "Project",
        secondary="project_members",
        back_populates="members"
    )
```

## Key Requirements for String References

### 1. Models Must Be in Same Registry

```python
# atoms/database/base.py
from sqlalchemy.orm import declarative_base

# Shared base for all models
Base = declarative_base()

# All features use the same Base
# features/users/models.py
from app.atoms.database import Base

class User(Base):  # Same Base!
    __tablename__ = "users"
```

### 2. Models Must Be Imported Before Use

```python
# atoms/database/__init__.py
# Import all models to register them with SQLAlchemy
def import_all_models():
    """Import all models to register them with mapper."""
    from app.features.users.models import User
    from app.features.projects.models import Project
    from app.features.organizations.models import Organization
    # ... import all models

# Call this during app startup
import_all_models()
```

Or use a more elegant solution:

```python
# main.py or app factory
from sqlalchemy.orm import configure_mappers

# Import all feature modules
for feature in ['users', 'projects', 'organizations']:
    __import__(f'app.features.{feature}.models')

# Configure all mappers after imports
configure_mappers()
```

## Common Patterns

### One-to-Many Relationship

```python
# features/projects/models.py
class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID, primary_key=True)
    organization_id = Column(UUID, ForeignKey("organizations.id"))
    
    # String reference
    organization = relationship("Organization", back_populates="projects")
    metrics = relationship("Metric", back_populates="project")

# features/metrics/models.py  
class Metric(Base):
    __tablename__ = "metrics"
    
    id = Column(UUID, primary_key=True)
    project_id = Column(UUID, ForeignKey("projects.id"))
    
    # String reference back
    project = relationship("Project", back_populates="metrics")
```

### Many-to-Many with Association Table

```python
# features/project_members/models.py
class ProjectMember(Base):
    """Association table for project-user many-to-many."""
    __tablename__ = "project_members"
    
    project_id = Column(UUID, ForeignKey("projects.id"), primary_key=True)
    user_id = Column(UUID, ForeignKey("users.id"), primary_key=True)
    role = Column(String, nullable=False)
    joined_at = Column(DateTime, default=datetime.utcnow)

# features/projects/models.py
class Project(Base):
    __tablename__ = "projects"
    
    # Many-to-many via string reference
    members = relationship(
        "User",
        secondary="project_members",
        back_populates="member_projects",
        overlaps="project_memberships"
    )
    
    # If you need the association object
    project_memberships = relationship(
        "ProjectMember",
        cascade="all, delete-orphan"
    )
```

### Self-Referential Relationships

```python
# features/organizations/models.py
class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(UUID, primary_key=True)
    parent_id = Column(UUID, ForeignKey("organizations.id"))
    
    # Self-referential works with string too
    parent = relationship(
        "Organization",
        remote_side=[id],
        backref="children"
    )
```

## Advanced String Reference Features

### Lazy Loading Options

```python
class Project(Base):
    # Different loading strategies
    owner = relationship("User", lazy="select")  # Default
    members = relationship("User", lazy="joined")  # Eager load
    metrics = relationship("Metric", lazy="dynamic")  # Query object
    files = relationship("File", lazy="subquery")  # Subquery load
```

### Using Class Name Resolution

```python
class Project(Base):
    # Can use module.Class format for clarity
    owner = relationship(
        "app.features.users.models.User",
        back_populates="owned_projects"
    )
```

### Handling Circular Dependencies

If you get circular dependency errors:

```python
# features/projects/models.py
class Project(Base):
    # Use strings for both sides
    owner = relationship(
        "User",
        back_populates="owned_projects",
        foreign_keys="Project.owner_id"  # Explicitly specify
    )
```

## Testing Relationships

```python
# tests/features/test_relationships.py
async def test_project_owner_relationship():
    """Ensure string relationships work correctly."""
    
    # Create user
    user = User(email="owner@example.com")
    db.add(user)
    
    # Create project with owner
    project = Project(name="Test Project", owner=user)
    db.add(project)
    await db.commit()
    
    # Test relationship works
    await db.refresh(project)
    assert project.owner.email == "owner@example.com"
    assert user.owned_projects[0].name == "Test Project"
```

## Common Gotchas and Solutions

### 1. Model Not Found

```python
# Error: Can't find model 'User'
# Solution: Ensure model is imported before relationship is used
```

### 2. Circular Import Issues

```python
# Instead of importing in models.py
# Import all models in a central location at startup
```

### 3. Back-populates Mismatch

```python
# Ensure both sides match
owner = relationship("User", back_populates="owned_projects")
# User model must have:
owned_projects = relationship("Project", back_populates="owner")
```

## Migration from Direct Imports

If you have existing code with direct imports:

```python
# Before: Direct import
from app.features.users.models import User
owner = relationship(User, back_populates="owned_projects")

# After: String reference
owner = relationship("User", back_populates="owned_projects")
```

This is a safe, mechanical refactoring that maintains all functionality.

## Benefits of This Approach

1. **No cross-feature imports** - Maintains architectural boundaries
2. **Full ORM power** - All SQLAlchemy features work
3. **Type hints** - Modern IDEs can still infer types from strings
4. **Easy testing** - Relationships work normally in tests
5. **Future proof** - Easy to extract features later

## Summary

String references in SQLAlchemy are:
- ✅ Fully supported and battle-tested
- ✅ Maintain feature independence
- ✅ Keep all ORM benefits
- ✅ Work with all relationship types
- ✅ Compatible with type checkers (with plugins)

This is the recommended approach for cross-feature relationships in Atomic Architecture.