import uuid
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnauthorizedAccessError
from app.models.business import Order, Payment, Subscription
from app.models.support import Ticket, TicketMessage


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
    if order_id is not None:
        owned_order = (
            await db.execute(
                select(Order.id).where(Order.id == order_id, Order.customer_id == customer_id)
            )
        ).scalar_one_or_none()
        if owned_order is None:
            raise UnauthorizedAccessError("Referenced order not found for customer.")

    if subscription_id is not None:
        owned_sub = (
            await db.execute(
                select(Subscription.id).where(
                    Subscription.id == subscription_id,
                    Subscription.customer_id == customer_id,
                )
            )
        ).scalar_one_or_none()
        if owned_sub is None:
            raise UnauthorizedAccessError("Referenced subscription not found for customer.")

    if payment_id is not None:
        owned_pay = (
            await db.execute(
                select(Payment.id).where(
                    Payment.id == payment_id,
                    Payment.customer_id == customer_id,
                )
            )
        ).scalar_one_or_none()
        if owned_pay is None:
            raise UnauthorizedAccessError("Referenced payment not found for customer.")

    ticket_id = uuid.uuid4()
    ticket_number = f"TKT-{uuid.uuid4().hex[:8].upper()}"

    ticket = Ticket(
        id=ticket_id,
        ticket_number=ticket_number,
        customer_id=customer_id,
        subject=subject[:255],
        description=description,
        category=category[:100] if category else None,
        priority=priority[:32] if priority else "medium",
        status="open",
        channel=channel if channel in ("chat", "email", "web") else "chat",
        created_by_type="ai_agent",
        order_id=order_id,
        subscription_id=subscription_id,
        payment_id=payment_id,
        ai_summary=ai_summary,
        ai_findings=ai_findings,
    )
    db.add(ticket)

    initial_message = TicketMessage(
        id=uuid.uuid4(),
        ticket_id=ticket_id,
        author_type="ai",
        author_id=None,
        body=f"Escalated by SupportOps AI.\n\nSummary: {ai_summary}",
        is_internal=True,
    )
    db.add(initial_message)
    await db.flush()

    return {
        "id": str(ticket.id),
        "ticket_number": ticket.ticket_number,
        "status": ticket.status,
        "priority": ticket.priority,
        "subject": ticket.subject,
        "created_at": ticket.created_at.isoformat(),
    }


async def get_customer_tickets(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent support tickets for a customer."""
    stmt = (
        select(Ticket)
        .where(Ticket.customer_id == customer_id)
        .order_by(desc(Ticket.created_at))
        .limit(limit)
    )
    tickets = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": str(t.id),
            "ticket_number": t.ticket_number,
            "subject": t.subject,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "channel": t.channel,
            "ai_summary": t.ai_summary,
            "resolution_summary": t.resolution_summary,
            "created_at": t.created_at.isoformat(),
            "resolved_at": t.resolved_at.isoformat() if t.resolved_at else None,
        }
        for t in tickets
    ]
