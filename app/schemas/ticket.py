from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel


class CustomerTicketSummary(BaseModel):
    id: UUID
    ticket_number: str
    subject: str
    category: Optional[str] = None
    priority: str
    status: str
    channel: str
    ai_summary: Optional[str] = None
    resolution_summary: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None


class PaginatedCustomerTicketsResponse(BaseModel):
    items: list[CustomerTicketSummary]
    total: int
    limit: int
    offset: int
    has_more: bool


class CustomerTicketMessageItem(BaseModel):
    id: UUID
    author_type: str
    body: str
    created_at: datetime


class CustomerTicketDetailResponse(CustomerTicketSummary):
    description: str
    messages: list[CustomerTicketMessageItem]


class ConsoleTicketQueueItem(BaseModel):
    id: UUID
    ticketNumber: str
    subject: str
    category: str
    priority: str
    status: str
    customerName: str
    customerEmail: str
    createdAt: datetime
    updatedAt: datetime


class ConsoleTicketThreadMessage(BaseModel):
    id: UUID
    authorType: str
    authorName: str
    body: str
    isInternal: bool
    createdAt: datetime


class ConsoleTicketDetailResponse(ConsoleTicketQueueItem):
    description: str
    planName: str
    subscriptionStatus: str
    aiFindings: dict
    sourcesUsed: list[dict]
    suggestedReply: str
    messages: list[ConsoleTicketThreadMessage]


class ConsolePostMessageRequest(BaseModel):
    body: str
    is_internal: bool = False
