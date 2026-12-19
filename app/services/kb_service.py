from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


async def search_kb(
    db: AsyncSession,
    query: str,
    source_type: Optional[str] = None,
    category: Optional[str] = None,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Hybrid (pgvector + tsvector) search across KB documents and resolved tickets."""
    ...


async def get_kb_document(
    db: AsyncSession,
    document_id: UUID,
) -> Optional[dict[str, Any]]:
    """Fetch a single published KB document by ID."""
    ...
