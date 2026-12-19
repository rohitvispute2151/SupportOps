from typing import Any, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession


async def get_customer_profile(
    db: AsyncSession,
    customer_id: UUID,
) -> Optional[dict[str, Any]]:
    """Fetch customer account details and status."""
    ...


async def get_customer_subscriptions(
    db: AsyncSession,
    customer_id: UUID,
) -> list[dict[str, Any]]:
    """Fetch customer subscriptions with plan and product details."""
    ...


async def get_customer_orders(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent orders for a customer."""
    ...


async def get_order_details(
    db: AsyncSession,
    customer_id: UUID,
    order_number: str,
) -> Optional[dict[str, Any]]:
    """Fetch a specific order and its line items for a customer."""
    ...


async def get_customer_payments(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent payments including failure codes, failure messages, and refunds."""
    ...


async def get_customer_invoices(
    db: AsyncSession,
    customer_id: UUID,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Fetch recent invoices and payment statuses for a customer."""
    ...
