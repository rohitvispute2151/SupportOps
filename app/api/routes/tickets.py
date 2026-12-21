from typing import Literal, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.exceptions import UnauthorizedAccessError
from app.core.security import get_current_customer
from app.models.business import Customer
from app.schemas.ticket import (
    CustomerTicketDetailResponse,
    PaginatedCustomerTicketsResponse,
)
from app.services.ticket_service import (
    get_customer_ticket_detail,
    list_customer_tickets_paginated,
)

tickets_router = APIRouter(prefix="/tickets", tags=["Tickets"])


@tickets_router.get(
    "",
    response_model=PaginatedCustomerTicketsResponse,
    status_code=status.HTTP_200_OK,
    summary="List authenticated customer's support tickets with optional status filter",
)
async def list_my_tickets(
    ticket_status: Optional[
        Literal["open", "pending", "in_progress", "resolved", "closed"]
    ] = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> PaginatedCustomerTicketsResponse:
    data = await list_customer_tickets_paginated(
        db=db,
        customer_id=current_customer.id,
        ticket_status=ticket_status,
        limit=limit,
        offset=offset,
    )
    return PaginatedCustomerTicketsResponse(**data)


@tickets_router.get(
    "/{ticket_id}",
    response_model=CustomerTicketDetailResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a customer-owned ticket and its public messages",
)
async def get_my_ticket(
    ticket_id: UUID,
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> CustomerTicketDetailResponse:
    try:
        data = await get_customer_ticket_detail(
            db=db,
            customer_id=current_customer.id,
            ticket_id=ticket_id,
        )
        return CustomerTicketDetailResponse(**data)
    except UnauthorizedAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
