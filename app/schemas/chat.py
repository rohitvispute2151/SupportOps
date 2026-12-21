from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.config import settings


class ChatRequestModel(BaseModel):
    conversation_id: Optional[UUID] = None
    channel: Literal["chat", "email", "web"] = "chat"
    input_text: str = Field(
        ...,
        min_length=1,
        max_length=settings.MAX_CHAT_INPUT_LENGTH,
    )
    idempotency_key: Optional[str] = Field(default=None, max_length=128)

    @field_validator("input_text")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("input_text must not be empty or whitespace only.")
        return cleaned


class FeedbackRequestModel(BaseModel):
    message_id: UUID
    rating: Literal["up", "down"]


class ChatSource(BaseModel):
    document_id: UUID
    title: str
    chunk_id: Optional[UUID] = None
    chunk_index: Optional[int] = None
    excerpt: Optional[str] = None
    score: Optional[float] = None


class EvidenceItem(BaseModel):
    source_kind: Literal["kb_chunk", "business_record"]
    source_name: str
    document_id: Optional[UUID] = None
    chunk_id: Optional[UUID] = None
    chunk_index: Optional[int] = None
    record_id: Optional[str] = None
    excerpt: str
    score: Optional[float] = None


class VerificationResult(BaseModel):
    verified: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    deterministic_checks: dict[str, Any] = Field(default_factory=dict)
    unsupported_claims: list[str] = Field(default_factory=list)
    action_taken: Literal["accepted", "clarification_requested", "escalated"]
    reason: Optional[str] = None


class ChatResponseModel(BaseModel):
    conversation_id: UUID
    message_id: UUID
    reply: str
    ticket_id: Optional[UUID] = None
    escalated: bool = False
    sources: list[ChatSource] = Field(default_factory=list)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    verification: Optional[VerificationResult] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
