from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


async def create_support_ticket(
    db: AsyncSession,
    customer_id: UUID,
    subject: str,
    description: str,
    category: str,
    priority: str,
    channel: str,
    ai_summary: str,
    ai_findings: dict[str, Any],
    order_id: Optional[UUID] = None,
    subscription_id: Optional[UUID] = None,
    payment_id: Optional[UUID] = None,
) -> dict[str, Any]:
    """Create an escalated support ticket with AI investigation summary and findings."""
    ...


async def get_customer_tickets(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent support tickets for a customer."""
    ...
