"""Factory classes for generating test data for the players feature."""

import factory
from factory.alchemy import SQLAlchemyModelFactory
from faker import Faker

from app.features.players.models import Player
from app.features.players.schemas.enums import Position

fake = Faker()


class PlayerFactory(SQLAlchemyModelFactory):
    """Factory for creating test Player instances."""

    class Meta:
        model = Player
        sqlalchemy_session_persistence = "commit"

    id = factory.Sequence(lambda n: n + 1)
    nba_player_id = factory.Sequence(lambda n: 100000 + n)
    name = factory.Faker("name")
    positions = factory.LazyFunction(
        lambda: fake.random_elements(
            elements=[pos.value for pos in Position],
            length=fake.random_int(min=1, max=2),
            unique=True,
        )
    )
    team = factory.Faker(
        "random_element",
        elements=["LAL", "GSW", "BOS", "MIA", "CHI", "DAL", "PHX", "DEN"],
    )
    jersey_number = factory.Faker("random_int", min=0, max=99)
    height_inches = factory.Faker("random_int", min=68, max=87)  # 5'8" to 7'3"
    weight_pounds = factory.Faker("random_int", min=160, max=280)
    birth_date = factory.Faker("date_of_birth", minimum_age=18, maximum_age=40)
    is_active = True

    @classmethod
    def _create(cls, model_class, session=None, *args, **kwargs):
        """Override to handle async session if needed."""
        if session:
            cls._meta.sqlalchemy_session = session
        return super()._create(model_class, *args, **kwargs)

    @classmethod
    def create_batch_async(cls, size, session=None, **kwargs):
        """Create a batch of instances for async tests."""
        if session:
            cls._meta.sqlalchemy_session = session
        return [cls.build(**kwargs) for _ in range(size)]
