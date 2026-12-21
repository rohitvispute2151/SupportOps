import logging
import re
from typing import Any, Optional
from uuid import UUID

from langchain_core.messages import HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.retry import retry_with_backoff
from app.schemas.chat import EvidenceItem, VerificationResult
from app.services.audit_service import log_agent_action
from app.services.ticket_service import create_support_ticket

logger = logging.getLogger("SupportOps.verifier")

_IDENTIFIER_PATTERN = re.compile(
    r"\b(?:ORD-\d+|INV-\d+|TKT-[A-Z0-9]+|SKU-\d+|UI-\d+(?:-\d+)?)\b|\$\d+(?:,\d{3})*(?:\.\d{2})?",
    re.IGNORECASE,
)


class SemanticVerificationOutput(BaseModel):
    supported: bool = Field(
        description="True only if all factual claims in the draft reply are supported by the evidence."
    )
    confidence: float = Field(ge=0.0, le=1.0)
    unsupported_claims: list[str] = Field(default_factory=list)
    needs_clarification: bool = Field(default=False)
    should_escalate: bool = Field(default=False)
    reason: str


def run_deterministic_checks(
    reply: str,
    input_text: str,
    evidence: list[EvidenceItem],
) -> dict[str, Any]:
    """Perform deterministic grounding checks on the draft reply against retrieved evidence."""
    kb_count = sum(1 for e in evidence if e.source_kind == "kb_chunk")
    biz_count = sum(1 for e in evidence if e.source_kind == "business_record")
    has_evidence = len(evidence) > 0

    evidence_corpus = "\n".join(e.excerpt for e in evidence).lower()
    user_corpus = input_text.lower()

    found_tokens = sorted(set(_IDENTIFIER_PATTERN.findall(reply)))
    grounded: list[str] = []
    ungrounded: list[str] = []

    for token in found_tokens:
        norm = token.lower()
        # Normalize formatted currency (e.g. "$1,288.17" -> "1288.17") against raw JSON numbers
        numeric_norm = norm.lstrip("$").replace(",", "") if norm.startswith("$") else norm
        if (
            norm in evidence_corpus
            or norm in user_corpus
            or numeric_norm in evidence_corpus
            or numeric_norm in user_corpus
        ):
            grounded.append(token)
        else:
            ungrounded.append(token)

    return {
        "has_evidence": has_evidence,
        "kb_evidence_count": kb_count,
        "business_evidence_count": biz_count,
        "grounded_identifiers": grounded,
        "ungrounded_identifiers": ungrounded,
        "deterministic_passed": has_evidence and len(ungrounded) == 0,
    }


async def run_semantic_verification(
    input_text: str,
    reply: str,
    evidence: list[EvidenceItem],
) -> SemanticVerificationOutput:
    """Use structured LLM evaluation to check semantic alignment between reply and evidence."""
    evidence_block = "\n\n".join(
        f"[{idx + 1}] ({e.source_kind}: {e.source_name})\n{e.excerpt}"
        for idx, e in enumerate(evidence)
    )
    prompt = (
        "You are a strict fact-checking verifier for a customer support assistant.\n"
        "Compare the DRAFT REPLY against the RETRIEVED EVIDENCE.\n"
        "Mark supported=false if the draft reply makes factual claims about policies, prices, "
        "account status, orders, or payments that are NOT backed by the retrieved evidence.\n\n"
        f"USER QUESTION:\n{input_text}\n\n"
        f"RETRIEVED EVIDENCE:\n{evidence_block}\n\n"
        f"DRAFT REPLY:\n{reply}"
    )

    model_name = getattr(settings, "DEFAULT_CHAT_MODEL", "gemini-3.8-flash-lite")
    verifier_llm = ChatGoogleGenerativeAI(
        model=model_name,
        temperature=0.0,
    ).with_structured_output(SemanticVerificationOutput)

    try:
        return await retry_with_backoff(
            lambda: verifier_llm.ainvoke([HumanMessage(content=prompt)]),
            max_attempts=settings.LLM_RETRY_ATTEMPTS,
            base_delay=settings.LLM_RETRY_BASE_DELAY,
            operation_name="semantic_verification",
        )
    except Exception as exc:
        logger.warning("Semantic verification failed: %s", exc)
        return SemanticVerificationOutput(
            supported=False,
            confidence=0.0,
            unsupported_claims=["Semantic verifier unavailable"],
            needs_clarification=False,
            should_escalate=True,
            reason=f"Verification step failed: {exc}",
        )


async def verify_and_finalize_response(
    db: AsyncSession,
    customer_id: UUID,
    channel: str,
    input_text: str,
    draft_reply: str,
    evidence: list[EvidenceItem],
    ticket_id: Optional[UUID],
    escalated: bool,
    idempotency_key: Optional[str] = None,
) -> tuple[str, Optional[UUID], bool, VerificationResult]:
    """Run deterministic + semantic verification and escalate or request clarification if needed."""
    det = run_deterministic_checks(
        reply=draft_reply,
        input_text=input_text,
        evidence=evidence,
    )

    if escalated and ticket_id is not None:
        return (
            draft_reply,
            ticket_id,
            True,
            VerificationResult(
                verified=True,
                confidence=1.0,
                deterministic_checks=det,
                unsupported_claims=[],
                action_taken="escalated",
                reason="Issue escalated to a human support ticket by the agent.",
            ),
        )

    if not det["has_evidence"]:
        clarification_reply = (
            "I couldn't find enough information in our knowledge base or your account records "
            "to answer that confidently. Could you share a few more details—such as the specific "
            "product, order number, or error message you're seeing?"
        )
        return (
            clarification_reply,
            None,
            False,
            VerificationResult(
                verified=False,
                confidence=0.0,
                deterministic_checks=det,
                unsupported_claims=[],
                action_taken="clarification_requested",
                reason="No supporting KB or business-record evidence was retrieved.",
            ),
        )

    if det["ungrounded_identifiers"]:
        ungrounded_str = ", ".join(det["ungrounded_identifiers"])
        ticket = await create_support_ticket(
            db=db,
            customer_id=customer_id,
            subject="Escalated: Verification failed on support response",
            description=input_text,
            category="general",
            priority="medium",
            channel=channel,
            ai_summary="Deterministic verifier flagged ungrounded identifiers in draft response.",
            ai_findings={
                "ungrounded_identifiers": det["ungrounded_identifiers"],
                "evidence_count": len(evidence),
            },
            idempotency_key=idempotency_key,
        )
        new_ticket_id = UUID(ticket["id"])
        await log_agent_action(
            db=db,
            actor_type="ai_agent",
            action="ticket.auto_escalated",
            entity_type="ticket",
            entity_id=new_ticket_id,
            payload={"reason": f"Ungrounded identifiers: {ungrounded_str}"},
        )
        escalation_reply = (
            f"I want to make sure you get an accurate answer, so I've escalated this to our "
            f"support team under ticket **{ticket['ticket_number']}** for a specialist to review."
        )
        return (
            escalation_reply,
            new_ticket_id,
            True,
            VerificationResult(
                verified=False,
                confidence=0.0,
                deterministic_checks=det,
                unsupported_claims=[f"Ungrounded reference(s): {ungrounded_str}"],
                action_taken="escalated",
                reason=f"Deterministic check found ungrounded identifiers: {ungrounded_str}",
            ),
        )

    semantic = await run_semantic_verification(
        input_text=input_text,
        reply=draft_reply,
        evidence=evidence,
    )

    if semantic.supported and semantic.confidence >= 0.6:
        return (
            draft_reply,
            None,
            False,
            VerificationResult(
                verified=True,
                confidence=semantic.confidence,
                deterministic_checks=det,
                unsupported_claims=[],
                action_taken="accepted",
                reason=semantic.reason,
            ),
        )

    if semantic.should_escalate:
        ticket = await create_support_ticket(
            db=db,
            customer_id=customer_id,
            subject="Escalated: Insufficient evidence to resolve customer query",
            description=input_text,
            category="general",
            priority="medium",
            channel=channel,
            ai_summary=semantic.reason,
            ai_findings={
                "unsupported_claims": semantic.unsupported_claims,
                "confidence": semantic.confidence,
                "evidence_count": len(evidence),
            },
            idempotency_key=idempotency_key,
        )
        new_ticket_id = UUID(ticket["id"])
        await log_agent_action(
            db=db,
            actor_type="ai_agent",
            action="ticket.auto_escalated",
            entity_type="ticket",
            entity_id=new_ticket_id,
            payload={"reason": semantic.reason},
        )
        escalation_reply = (
            f"I don't have enough verified evidence to resolve this completely on my own, "
            f"so I've created support ticket **{ticket['ticket_number']}** for a human specialist to follow up."
        )
        return (
            escalation_reply,
            new_ticket_id,
            True,
            VerificationResult(
                verified=False,
                confidence=semantic.confidence,
                deterministic_checks=det,
                unsupported_claims=semantic.unsupported_claims,
                action_taken="escalated",
                reason=semantic.reason,
            ),
        )

    clarification_reply = (
        "I found some related information, but I don't have enough verified details to give a "
        "complete answer yet. Could you clarify your question or share any relevant order, "
        "subscription, or error details?"
    )
    return (
        clarification_reply,
        None,
        False,
        VerificationResult(
            verified=False,
            confidence=semantic.confidence,
            deterministic_checks=det,
            unsupported_claims=semantic.unsupported_claims,
            action_taken="clarification_requested",
            reason=semantic.reason,
        ),
    )
