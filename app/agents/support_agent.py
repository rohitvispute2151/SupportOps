import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID, uuid4
from dotenv import load_dotenv
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import settings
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
    return ChatGoogleGenerativeAI(model=model, timeout=10, max_retries=2)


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


class SupportOpsPipeline:
    """LangChain LCEL pipeline that orchestrates investigation, tool execution, and escalation."""

    def __init__(
        self,
        db: AsyncSession,
        customer_id: Optional[UUID] = None,
        channel: str = "chat",
        max_iterations: int = 8,
    ) -> None:
        self.db = db
        self.customer_id = customer_id
        self.channel = channel
        self.max_iterations = max_iterations
        self.tools = build_support_tools(
            db=db, customer_id=customer_id, channel=channel
        )
        self.tools_by_name = {t.name: t for t in self.tools}

    def build_chain(self) -> Runnable:
        """Assemble the prompt | llm.bind_tools(tools) LangChain runnable."""
        llm = create_support_llm().bind_tools(self.tools)
        build_chain = build_support_prompt() | llm
        return build_chain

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
                ai_msg: AIMessage = await chain.ainvoke(
                    {
                        "input": input_text,
                        "history": history,
                        "agent_scratchpad": scratchpad,
                    }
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

                tool_fn = self.tools_by_name.get(name)
                if tool_fn is None:
                    result: Any = {"error": f"Unknown tool: {name}"}
                else:
                    try:
                        result = await tool_fn.ainvoke(args)
                    except Exception as exc:
                        logger.warning("Tool %s failed: %s", name, exc)
                        result = {"error": f"Tool {name} failed: {exc}"}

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
                    has_data = (
                        isinstance(result, list) and len(result) > 0
                    ) or (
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

                scratchpad.append(
                    ToolMessage(
                        content=json.dumps(result, default=str),
                        tool_call_id=call_id,
                    )
                )

        verification = None
        if self.customer_id is not None:
            reply, ticket_id, escalated, verification = await verify_and_finalize_response(
                db=self.db,
                customer_id=self.customer_id,
                channel=self.channel,
                input_text=input_text,
                draft_reply=reply,
                evidence=evidence_items,
                ticket_id=ticket_id,
                escalated=escalated,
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


async def run_support_agent(
    db: AsyncSession,
    input_text: str,
    customer_id: UUID,
    conversation_id: Optional[UUID] = None,
    channel: str = "chat",
    rewrite: bool = settings.QUERY_REWRITE,
) -> ChatResponseModel:
    """Entry point for the FastAPI chat route: load history, run pipeline, persist messages & audit logs."""
    try:
        search_query = await rewrite_query(input_text) if rewrite else input_text
        print("query ::", input_text, "-> rewritten ::", search_query)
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
            content=f"query : {input_text} \n rewritten_query : {search_query}",
        )

        pipeline = SupportOpsPipeline(
            db=db,
            customer_id=customer_id,
            channel=channel,
        )
        response = await pipeline.ainvoke(
            input_text=search_query,
            history=history,
            conversation_id=conv_id,
        )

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
                    response.verification.model_dump()
                    if response.verification
                    else None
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
    except (SupportAgentError, SQLAlchemyError):
        await db.rollback()
        raise
    except Exception as exc:
        await db.rollback()
        logger.exception("Unexpected error in run_support_agent")
        raise SupportAgentError(
            "Unexpected failure while running support agent."
        ) from exc
