import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import UnauthorizedAccessError
from app.models.business import Customer, Order, Payment, Plan, Subscription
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
    idempotency_key: Optional[str] = None,
) -> dict[str, Any]:
    """Create an escalated support ticket with idempotency protection against duplicate retries."""
    recent_cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    active_statuses = ("open", "pending", "in_progress")

    if idempotency_key:
        existing_by_key = (
            await db.execute(
                select(Ticket)
                .where(
                    Ticket.customer_id == customer_id,
                    Ticket.status.in_(active_statuses),
                    Ticket.ai_findings["idempotency_key"].astext == idempotency_key,
                )
                .order_by(desc(Ticket.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if existing_by_key is not None:
            return {
                "id": str(existing_by_key.id),
                "ticket_number": existing_by_key.ticket_number,
                "status": existing_by_key.status,
                "priority": existing_by_key.priority,
                "subject": existing_by_key.subject,
                "created_at": existing_by_key.created_at.isoformat(),
                "deduplicated": True,
            }

    existing_recent = (
        await db.execute(
            select(Ticket)
            .where(
                Ticket.customer_id == customer_id,
                Ticket.subject == subject[:255],
                Ticket.description == description,
                Ticket.status.in_(active_statuses),
                Ticket.created_at >= recent_cutoff,
            )
            .order_by(desc(Ticket.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    if existing_recent is not None:
        return {
            "id": str(existing_recent.id),
            "ticket_number": existing_recent.ticket_number,
            "status": existing_recent.status,
            "priority": existing_recent.priority,
            "subject": existing_recent.subject,
            "created_at": existing_recent.created_at.isoformat(),
            "deduplicated": True,
        }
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

    findings_payload = dict(ai_findings or {})
    if idempotency_key:
        findings_payload["idempotency_key"] = idempotency_key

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
        ai_findings=findings_payload,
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


async def list_customer_tickets_paginated(
    db: AsyncSession,
    customer_id: UUID,
    ticket_status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    """List paginated tickets for customer_id with optional status filter."""
    filters = [Ticket.customer_id == customer_id]
    if ticket_status is not None:
        filters.append(Ticket.status == ticket_status)

    total = int(
        (await db.execute(select(func.count(Ticket.id)).where(*filters))).scalar_one()
        or 0
    )

    rows = (
        await db.execute(
            select(Ticket)
            .where(*filters)
            .order_by(desc(Ticket.created_at))
            .limit(limit)
            .offset(offset)
        )
    ).scalars().all()

    items = [
        {
            "id": t.id,
            "ticket_number": t.ticket_number,
            "subject": t.subject,
            "category": t.category,
            "priority": t.priority,
            "status": t.status,
            "channel": t.channel,
            "ai_summary": t.ai_summary,
            "resolution_summary": t.resolution_summary,
            "created_at": t.created_at,
            "updated_at": t.updated_at,
            "resolved_at": t.resolved_at,
        }
        for t in rows
    ]

    return {
        "items": items,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(items)) < total,
    }


async def get_customer_ticket_detail(
    db: AsyncSession,
    customer_id: UUID,
    ticket_id: UUID,
) -> dict[str, Any]:
    """Fetch a customer-owned ticket and its public (non-internal) messages."""
    ticket = (
        await db.execute(
            select(Ticket).where(
                Ticket.id == ticket_id,
                Ticket.customer_id == customer_id,
            )
        )
    ).scalar_one_or_none()
    if ticket is None:
        raise UnauthorizedAccessError("Ticket not found.")

    msgs = (
        await db.execute(
            select(TicketMessage)
            .where(
                TicketMessage.ticket_id == ticket.id,
                TicketMessage.is_internal.is_(False),
            )
            .order_by(TicketMessage.created_at)
        )
    ).scalars().all()

    return {
        "id": ticket.id,
        "ticket_number": ticket.ticket_number,
        "subject": ticket.subject,
        "category": ticket.category,
        "priority": ticket.priority,
        "status": ticket.status,
        "channel": ticket.channel,
        "ai_summary": ticket.ai_summary,
        "resolution_summary": ticket.resolution_summary,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "resolved_at": ticket.resolved_at,
        "description": ticket.description,
        "messages": [
            {
                "id": m.id,
                "author_type": m.author_type,
                "body": m.body,
                "created_at": m.created_at,
            }
            for m in msgs
        ],
    }


async def list_console_tickets(
    db: AsyncSession,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """List tickets for the agent console with optional status, priority, and category filters."""
    filters = []
    if status and status != "all":
        filters.append(Ticket.status == status)
    if priority and priority != "all":
        filters.append(Ticket.priority == priority)
    if category and category != "all":
        filters.append(Ticket.category == category)

    stmt = (
        select(Ticket, Customer.full_name, Customer.email)
        .join(Customer, Ticket.customer_id == Customer.id)
        .where(*filters)
        .order_by(desc(Ticket.created_at))
        .limit(limit)
    )
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": t.id,
            "ticketNumber": t.ticket_number,
            "subject": t.subject,
            "category": t.category or "general",
            "priority": t.priority,
            "status": t.status,
            "customerName": cust_name,
            "customerEmail": cust_email,
            "createdAt": t.created_at,
            "updatedAt": t.updated_at,
        }
        for t, cust_name, cust_email in rows
    ]


async def get_console_ticket_detail(
    db: AsyncSession,
    ticket_id: UUID,
) -> Optional[dict[str, Any]]:
    """Fetch full ticket detail, customer subscription, AI findings, and all messages for console."""
    row = (
        await db.execute(
            select(Ticket, Customer)
            .join(Customer, Ticket.customer_id == Customer.id)
            .where(Ticket.id == ticket_id)
        )
    ).one_or_none()
    if row is None:
        return None
    ticket, customer = row

    sub = (
        await db.execute(
            select(Subscription)
            .options(selectinload(Subscription.plan))
            .where(Subscription.customer_id == customer.id)
            .order_by(desc(Subscription.started_at))
            .limit(1)
        )
    ).scalar_one_or_none()

    msgs = (
        await db.execute(
            select(TicketMessage)
            .where(TicketMessage.ticket_id == ticket.id)
            .order_by(TicketMessage.created_at)
        )
    ).scalars().all()

    findings = ticket.ai_findings or {}
    return {
        "id": ticket.id,
        "ticketNumber": ticket.ticket_number,
        "subject": ticket.subject,
        "category": ticket.category or "general",
        "priority": ticket.priority,
        "status": ticket.status,
        "customerName": customer.full_name,
        "customerEmail": customer.email,
        "createdAt": ticket.created_at,
        "updatedAt": ticket.updated_at,
        "description": ticket.description,
        "planName": sub.plan.name if sub and sub.plan else "No active plan",
        "subscriptionStatus": sub.status if sub else "none",
        "aiFindings": {
            "intent": findings.get("intent", ticket.category or "general"),
            "confidence": findings.get("confidence", 0.85),
            "suggestedAction": findings.get(
                "suggested_action", "Review customer account and respond."
            ),
            "summary": ticket.ai_summary or ticket.description,
        },
        "sourcesUsed": [],
        "suggestedReply": ticket.resolution_summary
        or f"Hi {customer.full_name}, thank you for reaching out regarding {ticket.subject}. I am reviewing your account now.",
        "messages": [
            {
                "id": m.id,
                "authorType": m.author_type,
                "authorName": (
                    customer.full_name
                    if m.author_type == "customer"
                    else "SupportOps AI"
                    if m.author_type == "ai"
                    else "Support Agent"
                ),
                "body": m.body,
                "isInternal": m.is_internal,
                "createdAt": m.created_at,
            }
            for m in msgs
        ],
    }


async def post_console_ticket_message(
    db: AsyncSession,
    ticket_id: UUID,
    body: str,
    is_internal: bool = False,
) -> Optional[dict[str, Any]]:
    """Append a human agent reply or internal note to a ticket."""
    ticket = (
        await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ).scalar_one_or_none()
    if ticket is None:
        return None

    msg = TicketMessage(
        id=uuid.uuid4(),
        ticket_id=ticket.id,
        author_type="human",
        author_id=None,
        body=body,
        is_internal=is_internal,
    )
    db.add(msg)
    if not is_internal and ticket.status == "open":
        ticket.status = "in_progress"
    await db.commit()
    await db.refresh(msg)

    return {
        "id": msg.id,
        "authorType": msg.author_type,
        "authorName": "Support Agent",
        "body": msg.body,
        "isInternal": msg.is_internal,
        "createdAt": msg.created_at,
    }
