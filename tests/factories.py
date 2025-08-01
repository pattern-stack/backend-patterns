from datetime import datetime
from typing import Any, TypeVar

import factory
from faker import Faker
from sqlalchemy.ext.asyncio import AsyncSession

from pattern_stack.atoms.database import Base

fake = Faker()

T = TypeVar("T", bound=Base)


class BaseFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Base factory with common configuration for all model factories."""

    class Meta:
        abstract = True
        sqlalchemy_session_persistence = "commit"

    @classmethod
    async def create_batch_async(
        cls, session: AsyncSession, size: int, **kwargs
    ) -> list[Any]:
        """Create a batch of objects asynchronously."""
        objects = [cls.build(**kwargs) for _ in range(size)]
        for obj in objects:
            session.add(obj)
        await session.commit()
        return objects

    @classmethod
    def build_batch(cls, size: int, **kwargs) -> list[Any]:
        """Build a batch of objects without persisting."""
        return [cls.build(**kwargs) for _ in range(size)]


class TimestampedFactory(BaseFactory):
    """Factory for models with timestamp fields."""

    class Meta:
        abstract = True

    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)
