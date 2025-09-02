import pytest
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from pattern_stack.atoms.patterns.services.base import BaseService
from pattern_stack.core.reference_numbers import next_reference_number
from pattern_stack.testing.patterns_fixtures import TestCatalogPattern


class CatalogCreate(BaseModel):
    name: str
    sku: str


class CatalogService(BaseService[TestCatalogPattern, CatalogCreate, CatalogCreate]):
    model = TestCatalogPattern


@pytest.mark.asyncio
async def test_next_reference_number_sqlite() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
        numbers = {
            await next_reference_number(session, TestCatalogPattern) for _ in range(3)
        }

    await engine.dispose()

    assert len(numbers) == 3
    for num in numbers:
        assert num.startswith("SKU-")


@pytest.mark.asyncio
async def test_service_generates_reference_number(db) -> None:
    service = CatalogService()
    item = await service.create(db, CatalogCreate(name="Item", sku="SKU1"))
    assert item.reference_number.startswith("SKU-")
    assert len(item.reference_number) <= 50
