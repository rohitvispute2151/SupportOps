from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


async def get_or_create_conversation(
    db: AsyncSession,
    customer_id: Optional[UUID],
    conversation_id: Optional[UUID],
    channel: str,
) -> UUID:
    """Return an existing conversation ID or create a new conversation record."""
    ...


async def load_conversation_history(
    db: AsyncSession,
    conversation_id: UUID,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Load recent messages for a conversation in chronological order."""
    ...


async def save_message(
    db: AsyncSession,
    conversation_id: UUID,
    role: str,
    content: str,
    metadata: Optional[dict[str, Any]] = None,
) -> UUID:
    """Persist a conversation message and return its ID."""
    ...
