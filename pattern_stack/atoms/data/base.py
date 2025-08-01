"""SQLAlchemy declarative base with naming conventions."""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Naming conventions for constraints
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=convention)


class Base(DeclarativeBase):
    """Base class for all database models.

    Conventions:
    - Table names should be plural and snake_case
    - All models should inherit from this base
    - Use Mapped[] type annotations for columns
    """

    metadata = metadata

    # Prevent SQLAlchemy from automatically generating table names
    __abstract__ = True
