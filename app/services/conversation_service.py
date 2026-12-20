import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.support import Conversation, Message


async def get_or_create_conversation(
    db: AsyncSession,
    customer_id: Optional[UUID],
    conversation_id: Optional[UUID],
    channel: str,
) -> UUID:
    """Return an existing conversation ID or create a new conversation record."""
    if conversation_id is not None:
        stmt = select(Conversation).where(Conversation.id == conversation_id)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is not None:
            return existing.id

    conv_id = conversation_id or uuid.uuid4()
    conv = Conversation(
        id=conv_id,
        customer_id=customer_id,
        channel=channel,
        status="active",
        started_at=datetime.now(timezone.utc),
    )
    db.add(conv)
    await db.flush()
    return conv.id


async def load_conversation_history(
    db: AsyncSession,
    conversation_id: UUID,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Load recent messages for a conversation in chronological order."""
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(desc(Message.created_at))
        .limit(limit)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": str(msg.id),
            "role": msg.role,
            "content": msg.content,
            "metadata": msg.metadata_,
            "created_at": msg.created_at,
        }
        for msg in reversed(rows)
    ]


async def save_message(
    db: AsyncSession,
    conversation_id: UUID,
    role: str,
    content: str,
    metadata: Optional[dict[str, Any]] = None,
) -> UUID:
    """Persist a conversation message and return its ID."""
    msg = Message(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role=role,
        content=content,
        metadata_=metadata or {},
    )
    db.add(msg)
    await db.flush()
    return msg.id
