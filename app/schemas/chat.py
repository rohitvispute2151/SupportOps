from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID
from pydantic import BaseModel, Field


class ChatRequestModel(BaseModel):
    customer_id: Optional[UUID] = None
    conversation_id: Optional[UUID] = None
    channel: Literal["chat", "email", "web"] = "chat"
    input_text: str = Field(..., min_length=10)


class ChatSource(BaseModel):
    document_id: UUID
    title: str
    score: Optional[float] = None


class ChatResponseModel(BaseModel):
    conversation_id: UUID
    message_id: UUID
    reply: str
    ticket_id: Optional[UUID] = None
    escalated: bool = False
    sources: list[ChatSource] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
