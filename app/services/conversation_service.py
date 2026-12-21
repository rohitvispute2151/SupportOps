import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, func, select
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
    rewritten_query: Optional[str] = None,
) -> UUID:
    """Persist a conversation message and return its ID."""
    msg = Message(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role=role,
        content=content,
        rewritten_query=rewritten_query,
        metadata_=metadata or {},
    )
    db.add(msg)
    await db.flush()
    return msg.id


async def list_customer_conversations_paginated(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 15,
    offset: int = 0,
) -> dict[str, Any]:
    """List paginated conversations owned by customer_id with title/preview."""
    total = int(
        (
            await db.execute(
                select(func.count(Conversation.id)).where(
                    Conversation.customer_id == customer_id
                )
            )
        ).scalar_one()
        or 0
    )

    convs = (
        await db.execute(
            select(Conversation)
            .where(Conversation.customer_id == customer_id)
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()

    items: list[dict[str, Any]] = []
    for conv in convs:
        first_msg = (
            await db.execute(
                select(Message.content)
                .where(Message.conversation_id == conv.id, Message.role == "user")
                .order_by(Message.created_at)
                .limit(1)
            )
        ).scalar_one_or_none()
        last_msg = (
            await db.execute(
                select(Message.content)
                .where(Message.conversation_id == conv.id)
                .order_by(desc(Message.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()

        raw_title = (first_msg or "Support conversation").strip()
        title = raw_title[:48] + ("..." if len(raw_title) > 48 else "")
        preview = (last_msg or raw_title).strip()[:90]
        items.append(
            {
                "id": conv.id,
                "title": title,
                "preview": preview,
                "status": conv.status,
                "updated_at": conv.updated_at,
            }
        )

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(items)) < total,
    }


async def get_customer_conversation_messages(
    db: AsyncSession,
    customer_id: UUID,
    conversation_id: UUID,
) -> list[dict[str, Any]]:
    """Return all messages for a conversation owned by customer_id."""
    conv = (
        await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.customer_id == customer_id,
            )
        )
    ).scalar_one_or_none()
    if conv is None:
        raise UnauthorizedAccessError("Conversation not found.")

    msgs = (
        await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
        )
    ).scalars().all()

    return [
        {
            "id": m.id,
            "role": m.role,
            "content": m.content,
            "metadata": m.metadata_,
            "created_at": m.created_at,
        }
        for m in msgs
    ]
