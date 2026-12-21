from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ConversationItemResponse(BaseModel):
    id: UUID
    title: str
    preview: str
    status: str
    updated_at: datetime


class PaginatedConversationsResponse(BaseModel):
    items: list[ConversationItemResponse]
    total: int
    limit: int
    offset: int
    has_more: bool


class ConversationMessageResponse(BaseModel):
    id: UUID
    role: str
    content: str
    metadata: dict[str, Any]
    created_at: datetime
