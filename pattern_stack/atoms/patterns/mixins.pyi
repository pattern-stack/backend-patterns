from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

class ReferenceNumberMixin:
    reference_number: str | None

    async def ensure_reference_number(self, db: AsyncSession) -> None: ...
    def _generate_reference_number(self, session: Any = None) -> str | Any: ...
