import asyncio
import json
import logging
import re
import time
from collections.abc import AsyncIterator
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4
from dotenv import load_dotenv
from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    BaseMessage,
    HumanMessage,
    ToolMessage,
)
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
from app.core.db import async_session_factory
from app.core.retry import retry_with_backoff
from app.core.exceptions import (
    LLMServiceError,
    SupportAgentError,
    UnauthorizedAccessError,
)
from app.services.kb_service import rewrite_query
from app.agents.tools import build_support_tools
from app.agents.verifier import verify_and_finalize_response
from app.models.support import Conversation
from app.schemas.chat import ChatResponseModel, ChatSource, EvidenceItem
from app.services.audit_service import log_agent_action
from app.services.conversation_service import (
    get_or_create_conversation,
    load_conversation_history,
    save_message,
)

load_dotenv()

logger = logging.getLogger("SupportOps.agent")


SUPPORT_SYSTEM_PROMPT = (
    "You are SupportOps Agent, an AI customer support assistant. "
    "Your responsibility is to investigate customer issues, identify their root cause, and provide accurate, actionable resolutions. "
    "Use knowledge base search and business record lookup tools to retrieve relevant information about orders, subscriptions, invoices, payments, and support tickets. "
    "Base every response on verified evidence. Never invent information or assume facts that cannot be confirmed. "
    "If the issue cannot be resolved, the available evidence is insufficient, or further human assistance is required, "
    "call escalate_to_support_ticket with a concise ai_summary and structured ai_findings containing the issue, relevant evidence, investigation results, and unresolved details."
)


def build_support_prompt() -> ChatPromptTemplate:
    """Create the LangChain ChatPromptTemplate for the SupportOps agent."""
    return ChatPromptTemplate.from_messages(
        [
            ("system", SUPPORT_SYSTEM_PROMPT),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )


def create_support_llm(
    model: str = settings.DEFAULT_CHAT_MODEL,
) -> ChatGoogleGenerativeAI:
    """Instantiate the Gemini chat model for tool-calling support workflows."""
    return ChatGoogleGenerativeAI(model=model, timeout=15, max_retries=2)


def _extract_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        ]
        return "\n".join(p for p in parts if p).strip()
    return str(content)


_TOOL_DISPLAY_NAMES: dict[str, str] = {
    "search_knowledge_base": "Knowledge Base",
    "lookup_customer_profile": "Account Profile",
    "lookup_subscriptions": "Subscriptions",
    "lookup_orders": "Orders",
    "lookup_payments_and_invoices": "Billing & Payments",
    "lookup_existing_tickets": "Support History",
    "escalate_to_support_ticket": "Support Escalation",
}

_TOOL_STATUS_LABELS: dict[str, str] = {
    "search_knowledge_base": "Searching knowledge base...",
    "lookup_customer_profile": "Checking account profile...",
    "lookup_subscriptions": "Checking subscription details...",
    "lookup_orders": "Looking up recent orders...",
    "lookup_payments_and_invoices": "Checking payments and invoices...",
    "lookup_existing_tickets": "Checking existing support tickets...",
    "escalate_to_support_ticket": "Creating support ticket for escalation...",
}


def format_sse_event(event: str, data: dict[str, Any]) -> str:
    """Serialize an SSE frame compatible with the frontend SSEStreamParser."""
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _humanize_tool_name(name: str) -> str:
    return _TOOL_STATUS_LABELS.get(name, "Checking your account...")


def _display_tool_name(name: str) -> str:
    return _TOOL_DISPLAY_NAMES.get(name, "Support Check")


def _summarize_tool_result(name: str, result: Any) -> tuple[bool, str]:
    if isinstance(result, dict) and "error" in result:
        return False, str(result["error"])[:160]
    if name == "search_knowledge_base" and isinstance(result, list):
        return True, f"Found {len(result)} knowledge base article(s)"
    if name == "lookup_orders":
        if isinstance(result, list):
            return True, f"Retrieved {len(result)} order(s)"
        return True, "Retrieved order details"
    if name == "lookup_subscriptions" and isinstance(result, list):
        return True, f"Retrieved {len(result)} subscription(s)"
    if name == "lookup_payments_and_invoices" and isinstance(result, dict):
        payments = len(result.get("payments", []))
        invoices = len(result.get("invoices", []))
        return True, f"Retrieved {payments} payment(s) and {invoices} invoice(s)"
    if name == "lookup_existing_tickets" and isinstance(result, list):
        return True, f"Found {len(result)} existing ticket(s)"
    if name == "lookup_customer_profile":
        return True, "Retrieved customer profile"
    if name == "escalate_to_support_ticket" and isinstance(result, dict):
        ticket_num = result.get("ticket_number") or result.get("id", "")
        return True, f"Created support ticket {ticket_num}".strip()
    return True, "Completed"


class SupportOpsPipeline:
    """LangChain LCEL pipeline that orchestrates investigation, tool execution, and escalation."""

    def __init__(
        self,
        db: AsyncSession,
        customer_id: Optional[UUID] = None,
        channel: str = "chat",
        max_iterations: int = 8,
        idempotency_key: Optional[str] = None,
    ) -> None:
        self.db = db
        self.customer_id = customer_id
        self.channel = channel
        self.max_iterations = max_iterations
        self.idempotency_key = idempotency_key
        self.tools = build_support_tools(
            db=db,
            customer_id=customer_id,
            channel=channel,
            idempotency_key=idempotency_key,
        )
        self.tools_by_name = {t.name: t for t in self.tools}

    async def _execute_tool_with_timeout(
        self,
        name: str,
        args: dict[str, Any],
    ) -> Any:
        """Invoke a support tool with a bounded execution timeout."""
        tool_fn = self.tools_by_name.get(name)
        if tool_fn is None:
            return {"error": f"Unknown tool: {name}"}
        timeout = settings.TOOL_TIMEOUT_SECONDS
        try:
            return await asyncio.wait_for(tool_fn.ainvoke(args), timeout=timeout)
        except asyncio.TimeoutError:
            logger.warning("Tool %s timed out after %.1fs", name, timeout)
            return {"error": f"Tool {name} timed out after {timeout:.0f}s."}
        except Exception as exc:
            logger.warning("Tool %s failed: %s", name, exc)
            return {"error": f"Tool {name} failed: {exc}"}

    def build_chain(self) -> Runnable:
        """Assemble the prompt | llm.bind_tools(tools) LangChain runnable."""
        llm = create_support_llm().bind_tools(self.tools)
        build_chain = build_support_prompt() | llm
        return build_chain

    def _record_tool_evidence(
        self,
        name: str,
        result: Any,
        sources_by_doc: dict[str, ChatSource],
        evidence_items: list[EvidenceItem],
        ticket_id: Optional[UUID],
        escalated: bool,
    ) -> tuple[Optional[UUID], bool]:
        if name == "search_knowledge_base" and isinstance(result, list):
            for item in result:
                doc_id = item.get("document_id")
                chunk_id = item.get("chunk_id")
                content = item.get("content", "")
                if doc_id:
                    try:
                        parsed_doc_id = UUID(doc_id)
                        parsed_chunk_id = UUID(chunk_id) if chunk_id else None
                        if doc_id not in sources_by_doc:
                            sources_by_doc[doc_id] = ChatSource(
                                document_id=parsed_doc_id,
                                title=item.get("title", "KB Article"),
                                chunk_id=parsed_chunk_id,
                                chunk_index=item.get("chunk_index"),
                                excerpt=content[:400],
                                score=item.get("score"),
                            )
                        evidence_items.append(
                            EvidenceItem(
                                source_kind="kb_chunk",
                                source_name=item.get("title", "KB Article"),
                                document_id=parsed_doc_id,
                                chunk_id=parsed_chunk_id,
                                chunk_index=item.get("chunk_index"),
                                excerpt=content,
                                score=item.get("score"),
                            )
                        )
                    except (TypeError, ValueError):
                        logger.warning(
                            "Invalid UUID in KB result: doc=%s chunk=%s",
                            doc_id,
                            chunk_id,
                        )

        if name in (
            "lookup_customer_profile",
            "lookup_subscriptions",
            "lookup_orders",
            "lookup_payments_and_invoices",
            "lookup_existing_tickets",
        ):
            has_data = (isinstance(result, list) and len(result) > 0) or (
                isinstance(result, dict)
                and "error" not in result
                and any(bool(v) for v in result.values())
            )
            if has_data:
                evidence_items.append(
                    EvidenceItem(
                        source_kind="business_record",
                        source_name=name,
                        excerpt=json.dumps(result, default=str)[:2000],
                    )
                )

        if name == "escalate_to_support_ticket" and isinstance(result, dict):
            if result.get("id"):
                try:
                    ticket_id = UUID(result["id"])
                    escalated = True
                except (TypeError, ValueError):
                    logger.warning(
                        "Invalid ticket_id returned by escalation tool: %s",
                        result.get("id"),
                    )

        return ticket_id, escalated

    async def ainvoke(
        self,
        input_text: str,
        history: list[BaseMessage],
        conversation_id: Optional[UUID] = None,
    ) -> ChatResponseModel:
        """Run the tool-calling investigation loop and return a structured ChatResponseModel."""
        chain = self.build_chain()
        scratchpad: list[BaseMessage] = []
        sources_by_doc: dict[str, ChatSource] = {}
        evidence_items: list[EvidenceItem] = []
        tools_used: list[str] = []
        ticket_id: Optional[UUID] = None
        escalated = False

        reply = (
            "I was unable to complete the investigation within the step limit. "
            "Please try again or request a human support agent."
        )

        for _ in range(self.max_iterations):
            try:
                ai_msg: AIMessage = await retry_with_backoff(
                    lambda: chain.ainvoke(
                        {
                            "input": input_text,
                            "history": history,
                            "agent_scratchpad": scratchpad,
                        }
                    ),
                    max_attempts=settings.LLM_RETRY_ATTEMPTS,
                    base_delay=settings.LLM_RETRY_BASE_DELAY,
                    operation_name="support_agent_ainvoke",
                )
            except Exception as exc:
                logger.exception("LLM invocation failed in SupportOpsPipeline")
                raise LLMServiceError(
                    "Failed to generate a response from the AI model."
                ) from exc

            scratchpad.append(ai_msg)

            if not ai_msg.tool_calls:
                reply = _extract_text(ai_msg.content) or reply
                break
            logger.info(f"Tools called: {ai_msg.tool_calls}")
            for tool_call in ai_msg.tool_calls:
                name = tool_call["name"]
                args = tool_call.get("args", {})
                call_id = tool_call.get("id") or str(uuid4())
                tools_used.append(name)

                result = await self._execute_tool_with_timeout(name, args)

                ticket_id, escalated = self._record_tool_evidence(
                    name=name,
                    result=result,
                    sources_by_doc=sources_by_doc,
                    evidence_items=evidence_items,
                    ticket_id=ticket_id,
                    escalated=escalated,
                )

                scratchpad.append(
                    ToolMessage(
                        content=json.dumps(result, default=str),
                        tool_call_id=call_id,
                    )
                )

        verification = None
        if self.customer_id is not None:
            reply, ticket_id, escalated, verification = (
                await verify_and_finalize_response(
                    db=self.db,
                    customer_id=self.customer_id,
                    channel=self.channel,
                    input_text=input_text,
                    draft_reply=reply,
                    evidence=evidence_items,
                    ticket_id=ticket_id,
                    escalated=escalated,
                    idempotency_key=self.idempotency_key,
                )
            )

        return ChatResponseModel(
            conversation_id=conversation_id or uuid4(),
            message_id=uuid4(),
            reply=reply,
            ticket_id=ticket_id,
            escalated=escalated,
            sources=list(sources_by_doc.values()),
            evidence=evidence_items,
            verification=verification,
            metadata={"tools_used": tools_used},
            created_at=datetime.now(timezone.utc),
        )

    async def astream_progress(
        self,
        input_text: str,
        history: list[BaseMessage],
        conversation_id: Optional[UUID] = None,
    ) -> AsyncIterator[dict[str, Any]]:
        """Stream LangChain agent progress (status, tool_call, sources, handoff, token) as SSE-ready dicts."""
        chain = self.build_chain()
        scratchpad: list[BaseMessage] = []
        sources_by_doc: dict[str, ChatSource] = {}
        evidence_items: list[EvidenceItem] = []
        tools_used: list[str] = []
        ticket_id: Optional[UUID] = None
        escalated = False
        handoff_emitted = False

        reply = (
            "I was unable to complete the investigation within the step limit. "
            "Please try again or request a human support agent."
        )

        yield {"event": "status", "data": {"text": "Investigating your issue..."}}

        for iteration in range(self.max_iterations):
            if iteration > 0:
                yield {
                    "event": "status",
                    "data": {"text": "Analyzing retrieved information..."},
                }

            full_chunk: Optional[AIMessageChunk] = None
            drafting_status_sent = False

            try:
                async for chunk in chain.astream(
                    {
                        "input": input_text,
                        "history": history,
                        "agent_scratchpad": scratchpad,
                    }
                ):
                    full_chunk = chunk if full_chunk is None else full_chunk + chunk
                    if (
                        not drafting_status_sent
                        and not getattr(full_chunk, "tool_call_chunks", None)
                        and _extract_text(chunk.content)
                    ):
                        drafting_status_sent = True
                        yield {
                            "event": "status",
                            "data": {"text": "Drafting response..."},
                        }
            except Exception as exc:
                logger.exception("LLM streaming failed in SupportOpsPipeline")
                raise LLMServiceError(
                    "Failed to generate a response from the AI model."
                ) from exc

            if full_chunk is None:
                break

            ai_msg = AIMessage(
                content=full_chunk.content,
                tool_calls=getattr(full_chunk, "tool_calls", []) or [],
                additional_kwargs=full_chunk.additional_kwargs,
                response_metadata=full_chunk.response_metadata,
            )
            scratchpad.append(ai_msg)

            if not ai_msg.tool_calls:
                reply = _extract_text(ai_msg.content) or reply
                break

            logger.info("Tools called: %s", ai_msg.tool_calls)
            for tool_call in ai_msg.tool_calls:
                name = tool_call["name"]
                args = tool_call.get("args", {})
                call_id = tool_call.get("id") or str(uuid4())
                tools_used.append(name)

                yield {"event": "status", "data": {"text": _humanize_tool_name(name)}}

                t0 = time.perf_counter()
                result = await self._execute_tool_with_timeout(name, args)
                duration_ms = max(1, int((time.perf_counter() - t0) * 1000))

                success, summary = _summarize_tool_result(name, result)
                yield {
                    "event": "tool_call",
                    "data": {
                        "step": {
                            "id": call_id,
                            "toolName": _display_tool_name(name),
                            "summary": summary,
                            "durationMs": duration_ms,
                            "success": success,
                        }
                    },
                }

                prev_escalated = escalated
                ticket_id, escalated = self._record_tool_evidence(
                    name=name,
                    result=result,
                    sources_by_doc=sources_by_doc,
                    evidence_items=evidence_items,
                    ticket_id=ticket_id,
                    escalated=escalated,
                )

                if (
                    name == "escalate_to_support_ticket"
                    and escalated
                    and ticket_id is not None
                    and not prev_escalated
                ):
                    handoff_emitted = True
                    ticket_number = (
                        result.get("ticket_number")
                        if isinstance(result, dict) and result.get("ticket_number")
                        else str(ticket_id)[:8].upper()
                    )
                    yield {
                        "event": "handoff",
                        "data": {
                            "ticketNumber": str(ticket_number),
                            "status": "open",
                            "reason": args.get(
                                "ai_summary", "Escalated to support specialist."
                            ),
                        },
                    }

                scratchpad.append(
                    ToolMessage(
                        content=json.dumps(result, default=str),
                        tool_call_id=call_id,
                    )
                )

        verification = None
        if self.customer_id is not None:
            yield {
                "event": "status",
                "data": {"text": "Verifying response against evidence..."},
            }
            reply, ticket_id, escalated, verification = (
                await verify_and_finalize_response(
                    db=self.db,
                    customer_id=self.customer_id,
                    channel=self.channel,
                    input_text=input_text,
                    draft_reply=reply,
                    evidence=evidence_items,
                    ticket_id=ticket_id,
                    escalated=escalated,
                )
            )

            if escalated and ticket_id is not None and not handoff_emitted:
                handoff_emitted = True
                yield {
                    "event": "handoff",
                    "data": {
                        "ticketNumber": str(ticket_id)[:8].upper(),
                        "status": "open",
                        "reason": (
                            verification.reason
                            if verification and verification.reason
                            else "Escalated to human support."
                        ),
                    },
                }

        if sources_by_doc:
            yield {
                "event": "sources",
                "data": {
                    "items": [
                        {
                            "id": str(s.document_id),
                            "title": s.title,
                            "category": "kb",
                            "score": s.score,
                        }
                        for s in sources_by_doc.values()
                    ]
                },
            }

        tokens = re.findall(r"\S+\s*", reply) or [reply]
        for token in tokens:
            yield {"event": "token", "data": {"delta": token}}
            await asyncio.sleep(0)

        yield {
            "event": "_result",
            "data": ChatResponseModel(
                conversation_id=conversation_id or uuid4(),
                message_id=uuid4(),
                reply=reply,
                ticket_id=ticket_id,
                escalated=escalated,
                sources=list(sources_by_doc.values()),
                evidence=evidence_items,
                verification=verification,
                metadata={"tools_used": tools_used},
                created_at=datetime.now(timezone.utc),
            ),
        }


async def _prepare_conversation_turn(
    db: AsyncSession,
    input_text: str,
    customer_id: UUID,
    conversation_id: Optional[UUID],
    channel: str,
    rewrite: bool,
) -> tuple[UUID, str, list[BaseMessage]]:
    """Rewrite query, load history, and persist the incoming user message."""
    search_query = await rewrite_query(input_text) if rewrite else input_text
    conv_id = await get_or_create_conversation(
        db=db,
        customer_id=customer_id,
        conversation_id=conversation_id,
        channel=channel,
    )

    raw_history = await load_conversation_history(
        db=db,
        conversation_id=conv_id,
        customer_id=customer_id,
    )
    history: list[BaseMessage] = []
    for item in raw_history:
        if item["role"] == "user":
            history.append(HumanMessage(content=item["content"]))
        elif item["role"] == "assistant":
            history.append(AIMessage(content=item["content"]))

    await save_message(
        db=db,
        conversation_id=conv_id,
        role="user",
        content=input_text,
        rewritten_query=search_query,
    )
    return conv_id, search_query, history


async def _finalize_conversation_turn(
    db: AsyncSession,
    conv_id: UUID,
    customer_id: UUID,
    response: ChatResponseModel,
) -> ChatResponseModel:
    """Persist assistant response, link escalated ticket, write audit log, and commit."""
    assistant_msg_id = await save_message(
        db=db,
        conversation_id=conv_id,
        role="assistant",
        content=response.reply,
        metadata={
            "tools_used": response.metadata.get("tools_used", []),
            "ticket_id": str(response.ticket_id) if response.ticket_id else None,
            "sources": [str(s.document_id) for s in response.sources],
            "verification": (
                response.verification.model_dump() if response.verification else None
            ),
        },
    )
    response.message_id = assistant_msg_id

    if response.ticket_id is not None:
        await db.execute(
            update(Conversation)
            .where(
                Conversation.id == conv_id,
                Conversation.customer_id == customer_id,
            )
            .values(ticket_id=response.ticket_id)
        )

    await log_agent_action(
        db=db,
        actor_type="ai_agent",
        action="conversation.responded",
        entity_type="conversation",
        entity_id=conv_id,
        payload={
            "tools_used": response.metadata.get("tools_used", []),
            "escalated": response.escalated,
        },
    )
    await db.commit()
    return response


async def run_support_agent(
    db: AsyncSession,
    input_text: str,
    customer_id: UUID,
    conversation_id: Optional[UUID] = None,
    channel: str = "chat",
    rewrite: bool = settings.QUERY_REWRITE,
    idempotency_key: Optional[str] = None,
) -> ChatResponseModel:
    """Entry point for the FastAPI chat route: load history, run pipeline, persist messages & audit logs."""
    try:
        conv_id, search_query, history = await _prepare_conversation_turn(
            db=db,
            input_text=input_text,
            customer_id=customer_id,
            conversation_id=conversation_id,
            channel=channel,
            rewrite=rewrite,
        )
        pipeline = SupportOpsPipeline(
            db=db,
            customer_id=customer_id,
            channel=channel,
            idempotency_key=idempotency_key,
        )
        response = await pipeline.ainvoke(
            input_text=search_query,
            history=history,
            conversation_id=conv_id,
        )
        return await _finalize_conversation_turn(
            db=db,
            conv_id=conv_id,
            customer_id=customer_id,
            response=response,
        )
    except (SupportAgentError, SQLAlchemyError):
        await db.rollback()
        raise
    except Exception as exc:
        await db.rollback()
        logger.exception("Unexpected error in run_support_agent")
        raise SupportAgentError(
            "Unexpected failure while running support agent."
        ) from exc


async def run_support_agent_stream(
    input_text: str,
    customer_id: UUID,
    conversation_id: Optional[UUID] = None,
    channel: str = "chat",
    rewrite: bool = settings.QUERY_REWRITE,
    idempotency_key: Optional[str] = None,
) -> AsyncIterator[str]:
    """Stream SupportOps agent progress and final response as SSE frames."""
    async with async_session_factory() as db:
        try:
            if rewrite:
                yield format_sse_event(
                    "status", {"text": "Understanding your request..."}
                )

            conv_id, search_query, history = await _prepare_conversation_turn(
                db=db,
                input_text=input_text,
                customer_id=customer_id,
                conversation_id=conversation_id,
                channel=channel,
                rewrite=rewrite,
            )

            pipeline = SupportOpsPipeline(
                db=db,
                customer_id=customer_id,
                channel=channel,
                idempotency_key=idempotency_key,
            )
            response: Optional[ChatResponseModel] = None
            async for item in pipeline.astream_progress(
                input_text=search_query,
                history=history,
                conversation_id=conv_id,
            ):
                if item["event"] == "_result":
                    response = item["data"]
                else:
                    yield format_sse_event(item["event"], item["data"])

            if response is not None:
                response = await _finalize_conversation_turn(
                    db=db,
                    conv_id=conv_id,
                    customer_id=customer_id,
                    response=response,
                )
                yield format_sse_event(
                    "done",
                    {
                        "conversationId": str(conv_id),
                        "messageId": str(response.message_id),
                    },
                )
        except asyncio.CancelledError:
            await db.rollback()
            raise
        except UnauthorizedAccessError as exc:
            await db.rollback()
            logger.warning(
                "Unauthorized resource access in /chat stream (customer_id=%s, conversation_id=%s)",
                customer_id,
                conversation_id,
            )
            yield format_sse_event(
                "error", {"message": str(exc) or "Resource not found."}
            )
        except LLMServiceError:
            await db.rollback()
            logger.error("LLM service error in /chat stream")
            yield format_sse_event(
                "error",
                {
                    "message": "AI support service is temporarily unavailable. Please try again shortly."
                },
            )
        except SQLAlchemyError:
            await db.rollback()
            logger.exception("Database error in /chat stream")
            yield format_sse_event(
                "error",
                {"message": "A database error occurred while processing your request."},
            )
        except SupportAgentError:
            await db.rollback()
            logger.exception("Agent error in /chat stream")
            yield format_sse_event(
                "error", {"message": "Support agent failed to process your request."}
            )
        except Exception:
            await db.rollback()
            logger.exception("Unexpected error in run_support_agent_stream")
            yield format_sse_event(
                "error", {"message": "An unexpected error occurred."}
            )
