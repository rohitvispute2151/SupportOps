import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedAccessError
from app.models.support import Conversation, Message


async def get_or_create_conversation(
    db: AsyncSession,
    customer_id: UUID,
    conversation_id: Optional[UUID],
    channel: str,
) -> UUID:
    """Return an existing owned conversation ID or create a new conversation for the customer."""
    if conversation_id is not None:
        stmt = select(Conversation).where(Conversation.id == conversation_id)
        existing = (await db.execute(stmt)).scalar_one_or_none()
        if existing is None or existing.customer_id != customer_id:
            # Non-disclosing message prevents cross-customer conversation enumeration.
            raise UnauthorizedAccessError("Conversation not found.")
        return existing.id

    conv = Conversation(
        id=uuid.uuid4(),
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
    customer_id: UUID,
    limit: int = 20,
) -> list[dict[str, Any]]:
    """Load recent messages for a conversation owned by customer_id in chronological order."""
    stmt = (
        select(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            Message.conversation_id == conversation_id,
            Conversation.customer_id == customer_id,
        )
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
