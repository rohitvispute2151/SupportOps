from typing import Any, Optional
from uuid import UUID

from langchain_core.tools import BaseTool, tool
from sqlalchemy.ext.asyncio import AsyncSession


def build_support_tools(
    db: AsyncSession,
    customer_id: Optional[UUID] = None,
    channel: str = "chat",
) -> list[BaseTool]:
    """Build LangChain tools scoped to the current DB session and customer."""

    @tool
    async def search_knowledge_base(
        query: str,
        source_type: Optional[str] = None,
        category: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        """Search product documentation, FAQs, troubleshooting guides, and resolved historical tickets."""
        ...

    @tool
    async def lookup_customer_profile() -> Optional[dict[str, Any]]:
        """Retrieve the current customer's account profile and status."""
        ...

    @tool
    async def lookup_subscriptions() -> list[dict[str, Any]]:
        """Retrieve the customer's active, trialing, past-due, or canceled subscriptions and plan details."""
        ...

    @tool
    async def lookup_orders(order_number: Optional[str] = None) -> list[dict[str, Any]]:
        """Retrieve the customer's recent orders or a specific order by order_number."""
        ...

    @tool
    async def lookup_payments_and_invoices() -> dict[str, Any]:
        """Retrieve the customer's recent invoices, payments (including failure codes/messages), and refunds."""
        ...

    @tool
    async def lookup_existing_tickets() -> list[dict[str, Any]]:
        """Retrieve the customer's existing or past support tickets."""
        ...

    @tool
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
        ...

    return [
        search_knowledge_base,
        lookup_customer_profile,
        lookup_subscriptions,
        lookup_orders,
        lookup_payments_and_invoices,
        lookup_existing_tickets,
        escalate_to_support_ticket,
    ]
