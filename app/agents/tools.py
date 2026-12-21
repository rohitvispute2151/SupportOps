from typing import Any, Literal, Optional
from uuid import UUID

from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.audit_service import log_agent_action
from app.services.customer_service import (
    get_customer_invoices,
    get_customer_orders,
    get_customer_payments,
    get_customer_profile,
    get_customer_subscriptions,
    get_order_details,
)
from app.services.kb_service import search_kb
from app.services.ticket_service import create_support_ticket, get_customer_tickets

MISSING_CUSTOMER_ERROR = {
    "error": "No customer_id is associated with this conversation. Ask the user to provide their email or account details."
}


def _parse_optional_uuid(value: Optional[str]) -> Optional[UUID]:
    if not value:
        return None
    try:
        return UUID(value)
    except ValueError:
        return None


class SearchKBInput(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    source_type: Optional[str] = Field(default=None, max_length=64)
    category: Optional[str] = Field(default=None, max_length=64)

    @field_validator("query")
    @classmethod
    def _strip_query(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Search query must not be empty.")
        return cleaned


class LookupOrdersInput(BaseModel):
    order_number: Optional[str] = Field(default=None, min_length=1, max_length=64)


class EscalateTicketInput(BaseModel):
    subject: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=3, max_length=4000)
    category: str = Field(..., min_length=1, max_length=100)
    priority: Literal["low", "medium", "high", "urgent"] = "medium"
    ai_summary: str = Field(..., min_length=3, max_length=2000)
    ai_findings: dict[str, Any] = Field(default_factory=dict)
    order_id: Optional[str] = Field(default=None, max_length=64)
    subscription_id: Optional[str] = Field(default=None, max_length=64)
    payment_id: Optional[str] = Field(default=None, max_length=64)


def build_support_tools(
    db: AsyncSession,
    customer_id: Optional[UUID] = None,
    channel: str = "chat",
    idempotency_key: Optional[str] = None,
) -> list[BaseTool]:
    """Build LangChain tools scoped to the current DB session and customer."""

    @tool(args_schema=SearchKBInput)
    async def search_knowledge_base(
        query: str,
        source_type: Optional[str] = None,
        category: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Search product documentation, FAQs, troubleshooting guides, and resolved historical tickets."""
        return await search_kb(
            db=db,
            query=query,
            source_type=source_type,
            category=category,
            top_k=5,
        )

    @tool
    async def lookup_customer_profile() -> dict[str, Any]:
        """Retrieve the current customer's account profile and status."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR
        profile = await get_customer_profile(db=db, customer_id=customer_id)
        if profile is None:
            return {"error": f"Customer {customer_id} was not found."}
        return profile

    @tool
    async def lookup_subscriptions() -> list[dict[str, Any]] | dict[str, Any]:
        """Retrieve the customer's active, trialing, past-due, or canceled subscriptions and plan details."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR
        return await get_customer_subscriptions(db=db, customer_id=customer_id)

    @tool(args_schema=LookupOrdersInput)
    async def lookup_orders(
        order_number: Optional[str] = None,
    ) -> list[dict[str, Any]] | dict[str, Any]:
        """Retrieve the customer's recent orders or a specific order by order_number."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR
        if order_number:
            order = await get_order_details(
                db=db,
                customer_id=customer_id,
                order_number=order_number,
            )
            if order is None:
                return {
                    "error": f"Order {order_number} was not found for this customer."
                }
            return order
        return await get_customer_orders(db=db, customer_id=customer_id)

    @tool
    async def lookup_payments_and_invoices() -> dict[str, Any]:
        """Retrieve the customer's recent invoices, payments (including failure codes/messages), and refunds."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR
        payments = await get_customer_payments(db=db, customer_id=customer_id)
        invoices = await get_customer_invoices(db=db, customer_id=customer_id)
        return {
            "payments": payments,
            "invoices": invoices,
        }

    @tool
    async def lookup_existing_tickets() -> list[dict[str, Any]] | dict[str, Any]:
        """Retrieve the customer's existing or past support tickets."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR
        return await get_customer_tickets(db=db, customer_id=customer_id)

    @tool(args_schema=EscalateTicketInput)
    async def escalate_to_support_ticket(
        subject: str,
        description: str,
        category: str,
        priority: str,
        ai_summary: str,
        ai_findings: dict[str, Any],
        order_id: Optional[str] = None,
        subscription_id: Optional[str] = None,
        payment_id: Optional[str] = None,
    ) -> dict[str, Any]:
        """Create a support ticket for human review when the issue cannot be resolved confidently."""
        if customer_id is None:
            return MISSING_CUSTOMER_ERROR

        ticket = await create_support_ticket(
            db=db,
            customer_id=customer_id,
            subject=subject,
            description=description,
            category=category,
            priority=priority,
            channel=channel,
            ai_summary=ai_summary,
            ai_findings=ai_findings,
            order_id=_parse_optional_uuid(order_id),
            subscription_id=_parse_optional_uuid(subscription_id),
            payment_id=_parse_optional_uuid(payment_id),
            idempotency_key=idempotency_key,
        )
        await log_agent_action(
            db=db,
            actor_type="ai_agent",
            action="ticket.escalated",
            entity_type="ticket",
            entity_id=UUID(ticket["id"]),
            payload={
                "ticket_number": ticket["ticket_number"],
                "priority": priority,
                "category": category,
            },
        )
        return ticket

    return [
        search_knowledge_base,
        lookup_customer_profile,
        lookup_subscriptions,
        lookup_orders,
        lookup_payments_and_invoices,
        lookup_existing_tickets,
        escalate_to_support_ticket,
    ]
