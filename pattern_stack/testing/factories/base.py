"""Base factory classes with async support for Pattern Stack applications.

This module extends factory_boy with async capabilities and common patterns
for creating test data in Pattern Stack applications.
"""

from datetime import datetime
from typing import Any, TypeVar

import factory
from faker import Faker
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.database import Base

fake = Faker()

T = TypeVar("T", bound=Base)


class BaseFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Base factory with common configuration for all model factories.
    
    This factory provides the foundation for creating test data in Pattern Stack
    applications. It includes batch creation utilities and consistent configuration.
    
    Example:
        class UserFactory(BaseFactory):
            class Meta:
                model = User
                
            email = factory.Faker("email")
            name = factory.Faker("name")
    """

    class Meta:
        abstract = True
        sqlalchemy_session_persistence = "commit"

    @classmethod
    async def create_batch_async(
        cls, session: AsyncSession, size: int, **kwargs
    ) -> list[Any]:
        """Create a batch of objects asynchronously.
        
        Args:
            session: Async database session
            size: Number of objects to create
            **kwargs: Additional attributes for all objects
            
        Returns:
            List of created objects
        """
        objects = [cls.build(**kwargs) for _ in range(size)]
        for obj in objects:
            session.add(obj)
        await session.commit()
        return objects

    @classmethod
    def build_batch(cls, size: int, **kwargs) -> list[Any]:
        """Build a batch of objects without persisting.
        
        Args:
            size: Number of objects to build
            **kwargs: Additional attributes for all objects
            
        Returns:
            List of built objects (not persisted)
        """
        return [cls.build(**kwargs) for _ in range(size)]


class AsyncFactory(BaseFactory):
    """Enhanced factory with full async support for database operations.
    
    This factory extends BaseFactory with additional async methods for creating
    and managing test data in async database contexts.
    
    Example:
        class UserFactory(AsyncFactory):
            class Meta:
                model = User
                
            @classmethod
            async def create_async(cls, session: AsyncSession, **kwargs):
                obj = cls.build(**kwargs)
                session.add(obj)
                await session.commit()
                await session.refresh(obj)
                return obj
    """

    class Meta:
        abstract = True

    @classmethod
    async def create_async(cls, session: AsyncSession, **kwargs) -> Any:
        """Create a single object asynchronously with session refresh.
        
        Args:
            session: Async database session
            **kwargs: Object attributes
            
        Returns:
            The created and refreshed object
        """
        obj = cls.build(**kwargs)
        session.add(obj)
        await session.commit()
        await session.refresh(obj)
        return obj

    @classmethod
    async def create_batch_async(
        cls, session: AsyncSession, size: int, **kwargs
    ) -> list[Any]:
        """Create a batch of objects asynchronously with session refresh.
        
        Args:
            session: Async database session
            size: Number of objects to create
            **kwargs: Additional attributes for all objects
            
        Returns:
            List of created and refreshed objects
        """
        objects = [cls.build(**kwargs) for _ in range(size)]
        for obj in objects:
            session.add(obj)
        await session.commit()
        
        # Refresh all objects
        for obj in objects:
            await session.refresh(obj)
            
        return objects


class TimestampedFactory(BaseFactory):
    """Factory for models with timestamp fields.
    
    This factory automatically generates created_at and updated_at timestamps
    for models that follow the timestamped pattern.
    
    Example:
        class PostFactory(TimestampedFactory):
            class Meta:
                model = Post
                
            title = factory.Faker("sentence")
            content = factory.Faker("text")
            # created_at and updated_at are automatically generated
    """

    class Meta:
        abstract = True

    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)