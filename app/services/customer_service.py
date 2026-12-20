from typing import Any, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.business import (
    Customer,
    Invoice,
    Order,
    Payment,
    Plan,
    Subscription,
)


async def get_customer_profile(
    db: AsyncSession,
    customer_id: UUID,
) -> Optional[dict[str, Any]]:
    """Fetch customer account details and status."""
    stmt = select(Customer).where(Customer.id == customer_id)
    cust = (await db.execute(stmt)).scalar_one_or_none()
    if cust is None:
        return None

    return {
        "id": str(cust.id),
        "email": cust.email,
        "full_name": cust.full_name,
        "phone": cust.phone,
        "company_name": cust.company_name,
        "country": cust.country,
        "timezone": cust.timezone,
        "status": cust.status,
        "created_at": cust.created_at.isoformat(),
    }


async def get_customer_subscriptions(
    db: AsyncSession,
    customer_id: UUID,
) -> list[dict[str, Any]]:
    """Fetch customer subscriptions with plan and product details."""
    stmt = (
        select(Subscription)
        .options(selectinload(Subscription.plan).selectinload(Plan.product))
        .where(Subscription.customer_id == customer_id)
        .order_by(desc(Subscription.started_at))
    )
    subs = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": str(sub.id),
            "status": sub.status,
            "plan_name": sub.plan.name if sub.plan else None,
            "product_name": sub.plan.product.name if sub.plan and sub.plan.product else None,
            "billing_interval": sub.plan.billing_interval if sub.plan else None,
            "price_amount": str(sub.plan.price_amount) if sub.plan else None,
            "currency": sub.plan.currency if sub.plan else None,
            "started_at": sub.started_at.isoformat(),
            "trial_ends_at": sub.trial_ends_at.isoformat() if sub.trial_ends_at else None,
            "current_period_start": sub.current_period_start.isoformat(),
            "current_period_end": sub.current_period_end.isoformat(),
            "cancel_at_period_end": sub.cancel_at_period_end,
            "canceled_at": sub.canceled_at.isoformat() if sub.canceled_at else None,
            "cancel_reason": sub.cancel_reason,
        }
        for sub in subs
    ]


async def get_customer_orders(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent orders for a customer."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.customer_id == customer_id)
        .order_by(desc(Order.placed_at))
        .limit(limit)
    )
    orders = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": str(order.id),
            "order_number": order.order_number,
            "status": order.status,
            "currency": order.currency,
            "subtotal": str(order.subtotal),
            "tax": str(order.tax),
            "discount": str(order.discount),
            "total": str(order.total),
            "placed_at": order.placed_at.isoformat(),
            "fulfilled_at": order.fulfilled_at.isoformat() if order.fulfilled_at else None,
            "cancelled_at": order.cancelled_at.isoformat() if order.cancelled_at else None,
            "item_count": len(order.items),
        }
        for order in orders
    ]


async def get_order_details(
    db: AsyncSession,
    customer_id: UUID,
    order_number: str,
) -> Optional[dict[str, Any]]:
    """Fetch a specific order and its line items for a customer."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items))
        .where(Order.customer_id == customer_id, Order.order_number == order_number)
    )
    order = (await db.execute(stmt)).scalar_one_or_none()
    if order is None:
        return None

    return {
        "id": str(order.id),
        "order_number": order.order_number,
        "status": order.status,
        "currency": order.currency,
        "subtotal": str(order.subtotal),
        "tax": str(order.tax),
        "discount": str(order.discount),
        "total": str(order.total),
        "placed_at": order.placed_at.isoformat(),
        "fulfilled_at": order.fulfilled_at.isoformat() if order.fulfilled_at else None,
        "cancelled_at": order.cancelled_at.isoformat() if order.cancelled_at else None,
        "items": [
            {
                "id": str(item.id),
                "product_id": str(item.product_id),
                "plan_id": str(item.plan_id) if item.plan_id else None,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
                "line_total": str(item.line_total),
            }
            for item in order.items
        ],
    }


async def get_customer_payments(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent payments including failure codes, failure messages, and refunds."""
    stmt = (
        select(Payment)
        .options(selectinload(Payment.refunds))
        .where(Payment.customer_id == customer_id)
        .order_by(desc(Payment.attempted_at))
        .limit(limit)
    )
    payments = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": str(pay.id),
            "invoice_id": str(pay.invoice_id) if pay.invoice_id else None,
            "order_id": str(pay.order_id) if pay.order_id else None,
            "amount": str(pay.amount),
            "currency": pay.currency,
            "status": pay.status,
            "method": pay.method,
            "provider": pay.provider,
            "failure_code": pay.failure_code,
            "failure_message": pay.failure_message,
            "attempted_at": pay.attempted_at.isoformat(),
            "refunds": [
                {
                    "id": str(ref.id),
                    "amount": str(ref.amount),
                    "currency": ref.currency,
                    "reason": ref.reason,
                    "status": ref.status,
                    "requested_at": ref.requested_at.isoformat(),
                    "processed_at": ref.processed_at.isoformat() if ref.processed_at else None,
                }
                for ref in pay.refunds
            ],
        }
        for pay in payments
    ]


async def get_customer_invoices(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent invoices and payment statuses for a customer."""
    stmt = (
        select(Invoice)
        .where(Invoice.customer_id == customer_id)
        .order_by(desc(Invoice.issued_at))
        .limit(limit)
    )
    invoices = (await db.execute(stmt)).scalars().all()

    return [
        {
            "id": str(inv.id),
            "invoice_number": inv.invoice_number,
            "subscription_id": str(inv.subscription_id) if inv.subscription_id else None,
            "order_id": str(inv.order_id) if inv.order_id else None,
            "status": inv.status,
            "amount_due": str(inv.amount_due),
            "amount_paid": str(inv.amount_paid),
            "currency": inv.currency,
            "issued_at": inv.issued_at.isoformat(),
            "due_date": inv.due_date.isoformat() if inv.due_date else None,
            "paid_at": inv.paid_at.isoformat() if inv.paid_at else None,
        }
        for inv in invoices
    ]
