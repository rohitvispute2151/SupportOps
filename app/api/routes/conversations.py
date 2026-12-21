from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.exceptions import UnauthorizedAccessError
from app.core.security import get_current_customer
from app.models.business import Customer
from app.schemas.conversation import (
    ConversationMessageResponse,
    PaginatedConversationsResponse,
)
from app.services.conversation_service import (
    get_customer_conversation_messages,
    list_customer_conversations_paginated,
)

conversations_router = APIRouter(prefix="/conversations", tags=["Conversations"])


@conversations_router.get(
    "",
    response_model=PaginatedConversationsResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated customer's conversations with pagination",
)
async def list_customer_conversations(
    limit: int = Query(default=15, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> PaginatedConversationsResponse:
    data = await list_customer_conversations_paginated(
        db=db,
        customer_id=current_customer.id,
        limit=limit,
        offset=offset,
    )
    return PaginatedConversationsResponse(**data)


@conversations_router.get(
    "/{conversation_id}/messages",
    response_model=list[ConversationMessageResponse],
    status_code=status.HTTP_200_OK,
    summary="Get messages for a customer-owned conversation",
)
async def get_conversation_messages(
    conversation_id: UUID,
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationMessageResponse]:
    try:
        rows = await get_customer_conversation_messages(
            db=db,
            customer_id=current_customer.id,
            conversation_id=conversation_id,
        )
        return [ConversationMessageResponse(**row) for row in rows]
    except UnauthorizedAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
