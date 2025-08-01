import factory

from pattern_stack.features.users.models import User
from tests.factories import TimestampedFactory, fake
from tests.settings import test_settings


class UserFactory(TimestampedFactory):
    """Factory for creating User instances."""

    class Meta:
        model = User

    email = factory.LazyAttribute(lambda _: fake.unique.email())
    username = factory.LazyAttribute(lambda _: fake.unique.user_name())
    hashed_password = test_settings.DEFAULT_TEST_HASHED_PASSWORD
    full_name = factory.LazyAttribute(lambda _: fake.name())
    is_active = True
