from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.schemas.ticket import (
    ConsolePostMessageRequest,
    ConsoleTicketDetailResponse,
    ConsoleTicketQueueItem,
    ConsoleTicketThreadMessage,
)
from app.services.ticket_service import (
    get_console_ticket_detail,
    list_console_tickets,
    post_console_ticket_message,
)

console_router = APIRouter(prefix="/console", tags=["Console"])


@console_router.get(
    "/tickets",
    response_model=list[ConsoleTicketQueueItem],
    status_code=status.HTTP_200_OK,
)
async def get_console_queue(
    ticket_status: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> list[ConsoleTicketQueueItem]:
    rows = await list_console_tickets(
        db=db,
        status=ticket_status,
        priority=priority,
        category=category,
    )
    return [ConsoleTicketQueueItem(**r) for r in rows]


@console_router.get(
    "/tickets/{ticket_id}",
    response_model=ConsoleTicketDetailResponse,
    status_code=status.HTTP_200_OK,
)
async def get_console_ticket(
    ticket_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> ConsoleTicketDetailResponse:
    data = await get_console_ticket_detail(db=db, ticket_id=ticket_id)
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )
    return ConsoleTicketDetailResponse(**data)


@console_router.post(
    "/tickets/{ticket_id}/messages",
    response_model=ConsoleTicketThreadMessage,
    status_code=status.HTTP_201_CREATED,
)
async def post_console_message(
    ticket_id: UUID,
    req: ConsolePostMessageRequest,
    db: AsyncSession = Depends(get_db),
) -> ConsoleTicketThreadMessage:
    msg = await post_console_ticket_message(
        db=db,
        ticket_id=ticket_id,
        body=req.body,
        is_internal=req.is_internal,
    )
    if msg is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found.",
        )
    return ConsoleTicketThreadMessage(**msg)
