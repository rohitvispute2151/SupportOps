"""Seed the SupportOps database with realistic fake data using Faker.

Usage:
    uv run python scripts/seed_data.py
    uv run python scripts/seed_data.py --seed 123 --reset
"""

import argparse
import asyncio
import hashlib
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
from faker import Faker
from sqlalchemy import delete, func

# Ensure project root is on sys.path when executed as `python scripts/seed_data.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.db import async_session_factory, engine
from app.services.ingest_service import generate_embeddings
from app.models import (
    AuditLog,
    Conversation,
    Customer,
    Invoice,
    KBChunk,
    KBDocument,
    Message,
    Order,
    OrderItem,
    Payment,
    Plan,
    Product,
    Refund,
    Subscription,
    SupportAgent,
    Ticket,
    TicketMessage,
)

BATCH_SIZE = 100

FAILURE_REASONS = [
    ("card_declined", "Your card was declined by the issuing bank."),
    (
        "insufficient_funds",
        "Your card has insufficient funds to complete this payment.",
    ),
    ("expired_card", "Your card has expired. Please update your payment method."),
    (
        "authentication_required",
        "3D Secure authentication was not completed by the cardholder.",
    ),
    (
        "processing_error",
        "An error occurred while processing your card with the payment gateway.",
    ),
]


PRODUCTS_CATALOG = [
    (
        "SKU-0001",
        "Standard with Ads Streaming Plan",
        "Full HD 1080p streaming on 2 supported devices at a time with limited ad breaks and offline downloads on 2 mobile devices.",
        "Ad-Supported Tier",
        True,
    ),
    (
        "SKU-0002",
        "Standard Ad-Free Streaming Plan",
        "Unlimited ad-free movies, series, and mobile games in 1080p Full HD on 2 simultaneous screens with offline downloads.",
        "Streaming Plans",
        True,
    ),
    (
        "SKU-0003",
        "Premium 4K Ultra HD + Spatial Audio",
        "Our flagship ad-free streaming plan with 4K Ultra HD, Dolby Vision HDR, Spatial Audio, and 4 simultaneous screens.",
        "4K & Spatial Audio",
        True,
    ),
    (
        "SKU-0004",
        "Extra Member Slot (Ad-Free)",
        "Add one person outside your primary Household with their own profile, recommendations, and login on an ad-free plan.",
        "Extra Member Add-ons",
        True,
    ),
    (
        "SKU-0005",
        "Extra Member Slot (With Ads)",
        "Budget-friendly add-on seat for sharing access with one person outside your Household on the ad-supported tier.",
        "Extra Member Add-ons",
        True,
    ),
    (
        "SKU-0006",
        "Mobile Only Streaming Pass",
        "480p standard definition streaming and offline downloads exclusively on smartphones and tablets for on-the-go viewing.",
        "Mobile & Offline",
        True,
    ),
    (
        "SKU-0007",
        "Spatial Audio & Dolby Atmos Upgrade",
        "Enhanced cinema-grade surround sound and immersive spatial audio support for compatible Smart TVs, soundbars, and headphones.",
        "4K & Spatial Audio",
        True,
    ),
    (
        "SKU-0008",
        "Offline Travel Download Pack",
        "Expanded offline download quota allowing up to 100 downloaded titles per device across 6 mobile devices for flights and travel.",
        "Mobile & Offline",
        True,
    ),
    (
        "SKU-0009",
        "Annual Streaming Gift Card ($100)",
        "Prepaid digital gift card redeemable toward any monthly streaming plan or Extra Member add-on with no expiration date.",
        "Gift Cards & Bundles",
        True,
    ),
    (
        "SKU-0010",
        "Family Fiber & Streaming Bundle",
        "Partner-billed bundle combining high-speed home fiber internet with a Standard Ad-Free streaming subscription.",
        "Gift Cards & Bundles",
        False,
    ),
]

TICKET_TEMPLATES = [
    (
        "Monthly membership payment failed on renewal",
        "billing",
        "high",
        "My membership was put on hold because my card failed during monthly renewal. Can you check why the charge was declined?",
        "Subscriber experienced a failed recurring membership payment.",
        "Verified payment failure code with gateway and guided subscriber to update payment method to resume streaming.",
    ),
    (
        "Household verification blocking TV login",
        "account_access",
        "high",
        "My living room Smart TV says it's not part of my Household and asks for a temporary travel code every few days.",
        "Household primary Wi-Fi mismatch triggered device verification prompt.",
        "Walked member through updating their primary Household location on the home TV and re-verifying devices.",
    ),
    (
        "Requesting refund for duplicate membership charge",
        "refund",
        "medium",
        "I see two identical monthly charges on my card statement for the Premium 4K plan. Please refund the duplicate.",
        "Member reported duplicate billing for a single billing cycle.",
        "Confirmed duplicate transaction and issued a full refund to the original payment method.",
    ),
    (
        "Downgrade from Premium 4K to Standard with Ads",
        "subscription",
        "low",
        "We no longer need 4K Ultra HD or 4 simultaneous screens. Can we switch to the Standard with Ads plan for the next cycle?",
        "Member requested plan downgrade effective at next billing date.",
        "Scheduled plan downgrade for the end of the current billing period so 4K remains active until then.",
    ),
    (
        "Constant buffering and Error UI-800-3 on Smart TV",
        "playback",
        "urgent",
        "Shows keep buffering at 25% and then crash with Error Code UI-800-3 on my Samsung Smart TV even though my fiber speed is 200 Mbps.",
        "Smart TV app cache corruption or DNS routing issue causing UI-800-3 playback failure.",
        "Guided member through signing out of all devices, clearing TV app cache, and restarting router.",
    ),
    (
        "4K HDR titles only playing in 1080p HD",
        "playback",
        "medium",
        "I'm on the Premium Ultra HD plan, but movies are only streaming in 1080p instead of 4K Dolby Vision on my monitor.",
        "Playback quality capped at 1080p due to HDCP 2.2 or browser DRM limitation.",
        "Confirmed playback settings were set to High and advised switching to supported browser/app with HDCP 2.2.",
    ),
    (
        "Unable to add an Extra Member slot",
        "subscription",
        "medium",
        "I tried adding an Extra Member for my sister, but the option is greyed out on my Account page.",
        "Extra Member add-on unavailable due to third-party partner billing or Standard with Ads tier.",
        "Explained plan eligibility for Extra Member slots and helped transfer billing from partner bundle to direct.",
    ),
    (
        "Offline downloads expired while traveling",
        "playback",
        "low",
        "My downloaded episodes on iPad say 'Expired' even though I haven't watched them yet.",
        "Offline download license expired or reached per-title annual download limit.",
        "Explained 7-day / 48-hour offline license windows and showed how to renew downloads over Wi-Fi.",
    ),
]

KB_TEMPLATES = [
    (
        "Fixing Failed Membership Payments & Account Holds",
        "troubleshooting",
        "billing",
        (
            "## Why Your Account Is On Hold\n"
            "If a monthly renewal charge fails due to an expired card, insufficient funds, or bank decline, streaming is paused until billing succeeds.\n\n"
            "## How to Resume Streaming\n"
            "1. Go to Account > Membership & Billing > Manage Payment Info.\n"
            "2. Check the failure reason and confirm your card expiration date and security code.\n"
            "3. Complete any 3D Secure prompt from your bank or add a backup payment method (card, UPI, or gift card)."
        ),
    ),
    (
        "How Membership Refunds and Duplicate Charges Work",
        "faq",
        "refund",
        (
            "## Refund Eligibility & Timelines\n"
            "Duplicate charges or accidental renewals reported promptly are eligible for a full refund to your original payment method.\n"
            "- Card refunds typically settle within 5–10 business days.\n"
            "- UPI and bank transfers settle within 2–4 business days.\n\n"
            "## Canceled Mid-Cycle\n"
            "When you cancel a streaming plan, you keep full access until the end of your current billing period."
        ),
    ),
    (
        "Managing Your Household & Traveling With Your Account",
        "doc",
        "account_access",
        (
            "## What Is a Household?\n"
            "A Household is a collection of devices connected to the internet at your primary viewing location.\n\n"
            "## Setting or Updating Your Household\n"
            "1. Open the app on your primary TV while connected to home Wi-Fi.\n"
            "2. Select Get Help > Manage Household > Confirm Household.\n"
            "3. When traveling, select 'I'm Traveling' to receive a 14-day temporary verification code via email or SMS."
        ),
    ),
    (
        "Upgrading, Downgrading, or Pausing Your Streaming Plan",
        "faq",
        "subscription",
        (
            "## Changing Your Plan\n"
            "- **Upgrades** (e.g., Standard to Premium 4K Ultra HD) take effect immediately so you get 4K HDR and Spatial Audio right away.\n"
            "- **Downgrades** (e.g., Premium to Standard with Ads) take effect on your next billing date.\n\n"
            "## Extra Member Slots\n"
            "Standard and Premium plans billed directly can add Extra Member slots for someone outside your Household."
        ),
    ),
    (
        "Resolving Buffering, Low Quality, and Error UI-800-3",
        "troubleshooting",
        "playback",
        (
            "## Recommended Internet Speeds\n"
            "- **HD (1080p):** 5 Mbps or higher\n"
            "- **4K Ultra HD / HDR:** 15 Mbps or higher\n\n"
            "## Fixing Error UI-800-3 & Playback Drops\n"
            "1. Restart your Smart TV or streaming stick (unplug for 30 seconds).\n"
            "2. Sign out of the app and sign back in to refresh your device token.\n"
            "3. Ensure HDMI cables and displays support HDCP 2.2 for 4K playback."
        ),
    ),
]


def _q(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"))


async def _add_in_batches(session, instances: list[Any]) -> None:
    for i in range(0, len(instances), BATCH_SIZE):
        session.add_all(instances[i : i + BATCH_SIZE])
        await session.flush()


async def reset_database(session) -> None:
    """Clear all tables in reverse foreign-key dependency order."""
    tables_in_reverse_order = [
        AuditLog,
        KBChunk,
        KBDocument,
        Message,
        Conversation,
        TicketMessage,
        Ticket,
        SupportAgent,
        Refund,
        Payment,
        Invoice,
        OrderItem,
        Order,
        Subscription,
        Plan,
        Product,
        Customer,
    ]
    for model in tables_in_reverse_order:
        await session.execute(delete(model))
    await session.flush()


async def seed_database(seed: int, reset: bool) -> dict[str, int]:
    random.seed(seed)
    fake = Faker()
    Faker.seed(seed)

    now = datetime.now(timezone.utc)
    counts: dict[str, int] = {}

    async with async_session_factory() as session:
        async with session.begin():
            if reset:
                await reset_database(session)

            # 1. Customers (100)
            customers: list[Customer] = []
            used_emails: set[str] = set()
            for idx in range(100):
                email = fake.unique.email()
                while email in used_emails:
                    email = f"user{idx}.{fake.unique.email()}"
                used_emails.add(email)

                created_at = now - timedelta(days=random.randint(15, 365))
                updated_at = created_at + timedelta(days=random.randint(0, 14))
                status = random.choices(
                    ["active", "suspended", "closed"], weights=[85, 10, 5], k=1
                )[0]
                customers.append(
                    Customer(
                        id=uuid.uuid4(),
                        email=email,
                        full_name=fake.name(),
                        phone=fake.phone_number()[:50],
                        company_name=fake.company() if random.random() < 0.8 else None,
                        country=fake.country()[:100],
                        timezone=fake.timezone(),
                        status=status,
                        external_id=f"cus_{fake.lexify(text='??????????????')}",
                        created_at=created_at,
                        updated_at=updated_at,
                    )
                )
            await _add_in_batches(session, customers)
            counts["customers"] = len(customers)

            # 2. Products (10 meaningful streaming products for similarity search)
            products: list[Product] = []
            for sku, name, description, category, is_active in PRODUCTS_CATALOG:
                created_at = now - timedelta(days=random.randint(90, 400))
                products.append(
                    Product(
                        id=uuid.uuid4(),
                        sku=sku,
                        name=name,
                        description=description,
                        category=category,
                        is_active=is_active,
                        created_at=created_at,
                        updated_at=created_at + timedelta(days=random.randint(0, 30)),
                    )
                )
            await _add_in_batches(session, products)
            counts["products"] = len(products)

            # 3. Plans (1-2 per product)
            plans: list[Plan] = []
            for prod in products:
                intervals = ["month"] if random.random() < 0.4 else ["month", "year"]
                base_monthly = Decimal(random.choice([19, 29, 49, 99, 199]))
                for interval in intervals:
                    price = (
                        base_monthly
                        if interval == "month"
                        else _q(base_monthly * Decimal("10"))
                    )
                    plans.append(
                        Plan(
                            id=uuid.uuid4(),
                            product_id=prod.id,
                            name=f"{prod.name} ({interval.capitalize()}ly)",
                            billing_interval=interval,
                            price_amount=price,
                            currency="USD",
                            features={
                                "seats": random.choice([5, 15, 50, 200]),
                                "api_access": True,
                                "priority_support": interval == "year",
                            },
                            is_active=prod.is_active,
                            created_at=prod.created_at,
                            updated_at=prod.updated_at,
                        )
                    )
            await _add_in_batches(session, plans)
            counts["plans"] = len(plans)

            # 4. Subscriptions (~1 per customer)
            subscriptions: list[Subscription] = []
            subs_by_customer: dict[uuid.UUID, list[Subscription]] = {}
            for cust in customers:
                plan = random.choice(plans)
                status = random.choices(
                    ["active", "trialing", "past_due", "paused", "canceled"],
                    weights=[65, 12, 10, 5, 8],
                    k=1,
                )[0]
                started_at = cust.created_at + timedelta(days=random.randint(1, 10))
                trial_ends_at = (
                    started_at + timedelta(days=14) if random.random() < 0.6 else None
                )
                period_days = 30 if plan.billing_interval == "month" else 365
                current_period_start = max(
                    started_at, now - timedelta(days=random.randint(1, 25))
                )
                current_period_end = current_period_start + timedelta(days=period_days)

                canceled_at = None
                cancel_reason = None
                cancel_at_period_end = False
                if status == "canceled":
                    canceled_at = current_period_start + timedelta(
                        days=random.randint(1, 10)
                    )
                    cancel_reason = random.choice(
                        [
                            "Too expensive",
                            "Switched provider",
                            "No longer needed",
                            "Missing feature",
                        ]
                    )
                elif status == "active" and random.random() < 0.1:
                    cancel_at_period_end = True

                sub = Subscription(
                    id=uuid.uuid4(),
                    customer_id=cust.id,
                    plan_id=plan.id,
                    status=status,
                    started_at=started_at,
                    trial_ends_at=trial_ends_at,
                    current_period_start=current_period_start,
                    current_period_end=current_period_end,
                    cancel_at_period_end=cancel_at_period_end,
                    canceled_at=canceled_at,
                    cancel_reason=cancel_reason,
                    created_at=started_at,
                    updated_at=canceled_at or current_period_start,
                )
                subscriptions.append(sub)
                subs_by_customer.setdefault(cust.id, []).append(sub)
            await _add_in_batches(session, subscriptions)
            counts["subscriptions"] = len(subscriptions)

            # 5. Orders (2-4 per customer) & OrderItems
            orders: list[Order] = []
            order_items: list[OrderItem] = []
            orders_by_customer: dict[uuid.UUID, list[Order]] = {}
            order_seq = 1000
            for cust in customers:
                num_orders = random.randint(2, 4)
                for _ in range(num_orders):
                    order_seq += 1
                    placed_at = cust.created_at + timedelta(days=random.randint(1, 120))
                    if placed_at > now:
                        placed_at = now - timedelta(days=random.randint(1, 10))
                    status = random.choices(
                        ["fulfilled", "paid", "pending", "cancelled", "refunded"],
                        weights=[50, 25, 10, 8, 7],
                        k=1,
                    )[0]

                    order_id = uuid.uuid4()
                    subtotal = Decimal("0.00")
                    num_items = random.randint(1, 3)
                    for _item_idx in range(num_items):
                        prod = random.choice(products)
                        qty = random.randint(1, 3)
                        unit_price = _q(Decimal(random.uniform(15.0, 250.0)))
                        line_total = _q(unit_price * qty)
                        subtotal += line_total
                        order_items.append(
                            OrderItem(
                                id=uuid.uuid4(),
                                order_id=order_id,
                                product_id=prod.id,
                                plan_id=None,
                                quantity=qty,
                                unit_price=unit_price,
                                line_total=line_total,
                                created_at=placed_at,
                                updated_at=placed_at,
                            )
                        )

                    tax = _q(subtotal * Decimal("0.08"))
                    discount = (
                        _q(subtotal * Decimal("0.10"))
                        if random.random() < 0.25
                        else Decimal("0.00")
                    )
                    total = _q(subtotal + tax - discount)

                    fulfilled_at = (
                        placed_at + timedelta(days=random.randint(1, 5))
                        if status in ("fulfilled", "refunded")
                        else None
                    )
                    cancelled_at = (
                        placed_at + timedelta(hours=random.randint(1, 48))
                        if status == "cancelled"
                        else None
                    )
                    updated_at = fulfilled_at or cancelled_at or placed_at

                    order = Order(
                        id=order_id,
                        order_number=f"ORD-{order_seq}",
                        customer_id=cust.id,
                        status=status,
                        currency="USD",
                        subtotal=subtotal,
                        tax=tax,
                        discount=discount,
                        total=total,
                        external_id=f"ord_{fake.lexify(text='????????????')}",
                        placed_at=placed_at,
                        fulfilled_at=fulfilled_at,
                        cancelled_at=cancelled_at,
                        created_at=placed_at,
                        updated_at=updated_at,
                    )
                    orders.append(order)
                    orders_by_customer.setdefault(cust.id, []).append(order)
            await _add_in_batches(session, orders)
            await _add_in_batches(session, order_items)
            counts["orders"] = len(orders)
            counts["order_items"] = len(order_items)

            # 6. Invoices (for orders + subscription renewals)
            invoices: list[Invoice] = []
            inv_seq = 5000
            for order in orders:
                inv_seq += 1
                if order.status in ("paid", "fulfilled", "refunded"):
                    inv_status = "paid"
                    amount_paid = order.total
                    paid_at = order.placed_at + timedelta(minutes=random.randint(1, 30))
                elif order.status == "cancelled":
                    inv_status = "void"
                    amount_paid = Decimal("0.00")
                    paid_at = None
                else:
                    inv_status = "open"
                    amount_paid = Decimal("0.00")
                    paid_at = None

                invoices.append(
                    Invoice(
                        id=uuid.uuid4(),
                        invoice_number=f"INV-{inv_seq}",
                        customer_id=order.customer_id,
                        subscription_id=None,
                        order_id=order.id,
                        status=inv_status,
                        amount_due=order.total,
                        amount_paid=amount_paid,
                        currency=order.currency,
                        issued_at=order.placed_at,
                        due_date=order.placed_at + timedelta(days=14),
                        paid_at=paid_at,
                        created_at=order.placed_at,
                        updated_at=paid_at or order.updated_at,
                    )
                )

            plan_by_id = {p.id: p for p in plans}
            for sub in subscriptions:
                if sub.status == "trialing":
                    continue
                inv_seq += 1
                plan = plan_by_id[sub.plan_id]
                if sub.status == "active":
                    inv_status = "paid"
                    amount_paid = plan.price_amount
                    paid_at = sub.current_period_start + timedelta(minutes=5)
                elif sub.status == "past_due":
                    inv_status = "open"
                    amount_paid = Decimal("0.00")
                    paid_at = None
                else:
                    inv_status = random.choice(["void", "uncollectible"])
                    amount_paid = Decimal("0.00")
                    paid_at = None

                invoices.append(
                    Invoice(
                        id=uuid.uuid4(),
                        invoice_number=f"INV-{inv_seq}",
                        customer_id=sub.customer_id,
                        subscription_id=sub.id,
                        order_id=None,
                        status=inv_status,
                        amount_due=plan.price_amount,
                        amount_paid=amount_paid,
                        currency=plan.currency,
                        issued_at=sub.current_period_start,
                        due_date=sub.current_period_start + timedelta(days=7),
                        paid_at=paid_at,
                        created_at=sub.current_period_start,
                        updated_at=paid_at or sub.updated_at,
                    )
                )
            await _add_in_batches(session, invoices)
            counts["invoices"] = len(invoices)

            # 7. Payments
            payments: list[Payment] = []
            payments_by_customer: dict[uuid.UUID, list[Payment]] = {}
            succeeded_payments: list[Payment] = []
            for inv in invoices:
                if inv.status == "void":
                    continue
                if inv.status == "paid":
                    pay_status = "succeeded"
                    failure_code = None
                    failure_message = None
                    attempted_at = inv.paid_at or inv.issued_at
                elif inv.status in ("open", "uncollectible"):
                    pay_status = random.choices(
                        ["failed", "pending"], weights=[75, 25], k=1
                    )[0]
                    if pay_status == "failed":
                        failure_code, failure_message = random.choice(FAILURE_REASONS)
                    else:
                        failure_code, failure_message = None, None
                    attempted_at = inv.issued_at + timedelta(
                        hours=random.randint(1, 24)
                    )
                else:
                    continue

                provider = random.choice(["stripe", "razorpay"])
                method = random.choice(["card", "upi", "bank_transfer"])
                pay = Payment(
                    id=uuid.uuid4(),
                    customer_id=inv.customer_id,
                    invoice_id=inv.id,
                    order_id=inv.order_id,
                    amount=inv.amount_due,
                    currency=inv.currency,
                    status=pay_status,
                    method=method,
                    provider=provider,
                    provider_txn_id=f"{provider[:3]}_{fake.lexify(text='????????????????')}",
                    external_id=f"pay_{fake.lexify(text='????????????')}",
                    failure_code=failure_code,
                    failure_message=failure_message,
                    attempted_at=attempted_at,
                    created_at=attempted_at,
                    updated_at=attempted_at,
                )
                payments.append(pay)
                payments_by_customer.setdefault(inv.customer_id, []).append(pay)
                if pay_status == "succeeded":
                    succeeded_payments.append(pay)
            await _add_in_batches(session, payments)
            counts["payments"] = len(payments)

            # 8. Refunds (only on succeeded payments)
            refunds: list[Refund] = []
            refund_candidates = random.sample(
                succeeded_payments, k=min(25, len(succeeded_payments))
            )
            for pay in refund_candidates:
                requested_at = pay.attempted_at + timedelta(days=random.randint(1, 10))
                ref_status = random.choices(
                    ["succeeded", "pending", "failed", "canceled"],
                    weights=[75, 15, 5, 5],
                    k=1,
                )[0]
                is_full = random.random() < 0.7
                refund_amount = (
                    pay.amount if is_full else _q(pay.amount * Decimal("0.5"))
                )
                processed_at = (
                    requested_at + timedelta(hours=random.randint(2, 48))
                    if ref_status == "succeeded"
                    else None
                )
                if ref_status == "succeeded" and is_full:
                    pay.status = "refunded"
                    pay.updated_at = processed_at or requested_at

                refunds.append(
                    Refund(
                        id=uuid.uuid4(),
                        payment_id=pay.id,
                        amount=refund_amount,
                        currency=pay.currency,
                        reason=random.choice(
                            [
                                "Duplicate charge",
                                "Customer requested cancellation",
                                "Service outage credit",
                                "Accidental purchase",
                            ]
                        ),
                        status=ref_status,
                        requested_at=requested_at,
                        processed_at=processed_at,
                        created_at=requested_at,
                        updated_at=processed_at or requested_at,
                    )
                )
            await _add_in_batches(session, refunds)
            counts["refunds"] = len(refunds)

            # 9. Support Agents (10)
            agents: list[SupportAgent] = []
            roles = ["L1 Support", "L2 Technical", "Billing Specialist", "Support Lead"]
            teams = ["Billing", "Technical", "Enterprise", "General"]
            for i in range(10):
                created_at = now - timedelta(days=random.randint(60, 300))
                agents.append(
                    SupportAgent(
                        id=uuid.uuid4(),
                        name=fake.name(),
                        email=f"agent{i+1}@supportops.local",
                        role=random.choice(roles),
                        team=random.choice(teams),
                        is_active=i < 9,
                        created_at=created_at,
                        updated_at=created_at,
                    )
                )
            await _add_in_batches(session, agents)
            counts["support_agents"] = len(agents)

            # 10. Tickets (35) & TicketMessages
            tickets: list[Ticket] = []
            ticket_messages: list[TicketMessage] = []
            resolved_tickets: list[Ticket] = []
            for idx in range(1, 36):
                cust = random.choice(customers)
                subj, category, priority, desc, ai_sum, res_sum = random.choice(
                    TICKET_TEMPLATES
                )
                status = random.choices(
                    ["open", "pending", "in_progress", "resolved", "closed"],
                    weights=[20, 15, 20, 30, 15],
                    k=1,
                )[0]
                channel = random.choice(["chat", "email", "web"])
                created_by_type = random.choices(
                    ["customer", "ai_agent", "human"], weights=[70, 20, 10], k=1
                )[0]
                assignee = (
                    random.choice(agents)
                    if status != "open" or random.random() < 0.5
                    else None
                )

                cust_orders = orders_by_customer.get(cust.id, [])
                cust_subs = subs_by_customer.get(cust.id, [])
                cust_pays = payments_by_customer.get(cust.id, [])

                created_at = max(
                    cust.created_at, now - timedelta(days=random.randint(1, 45))
                )
                first_response_at = (
                    created_at + timedelta(minutes=random.randint(5, 120))
                    if status != "open"
                    else None
                )
                resolved_at = (
                    (first_response_at or created_at)
                    + timedelta(hours=random.randint(1, 48))
                    if status in ("resolved", "closed")
                    else None
                )
                updated_at = resolved_at or first_response_at or created_at

                t_id = uuid.uuid4()
                ticket = Ticket(
                    id=t_id,
                    ticket_number=f"TKT-{1000 + idx}",
                    customer_id=cust.id,
                    subject=f"{subj} (#{1000 + idx})",
                    description=desc,
                    category=category,
                    priority=priority,
                    status=status,
                    channel=channel,
                    created_by_type=created_by_type,
                    assigned_to=assignee.id if assignee else None,
                    order_id=(
                        random.choice(cust_orders).id
                        if cust_orders and random.random() < 0.5
                        else None
                    ),
                    subscription_id=(
                        cust_subs[0].id if cust_subs and random.random() < 0.5 else None
                    ),
                    payment_id=(
                        random.choice(cust_pays).id
                        if cust_pays and category in ("billing", "refund")
                        else None
                    ),
                    ai_summary=ai_sum,
                    ai_findings={
                        "intent": category,
                        "confidence": round(random.uniform(0.78, 0.98), 2),
                        "suggested_action": (
                            "escalate" if priority == "urgent" else "resolve"
                        ),
                    },
                    resolution_summary=(
                        res_sum if status in ("resolved", "closed") else None
                    ),
                    first_response_at=first_response_at,
                    resolved_at=resolved_at,
                    created_at=created_at,
                    updated_at=updated_at,
                )
                tickets.append(ticket)
                if status in ("resolved", "closed"):
                    resolved_tickets.append(ticket)

                # Initial customer message
                ticket_messages.append(
                    TicketMessage(
                        id=uuid.uuid4(),
                        ticket_id=t_id,
                        author_type="customer",
                        author_id=cust.id,
                        body=desc,
                        is_internal=False,
                        created_at=created_at,
                        updated_at=created_at,
                    )
                )
                if first_response_at:
                    ticket_messages.append(
                        TicketMessage(
                            id=uuid.uuid4(),
                            ticket_id=t_id,
                            author_type="ai",
                            author_id=None,
                            body=f"Automated triage summary: {ai_sum}",
                            is_internal=True,
                            created_at=first_response_at,
                            updated_at=first_response_at,
                        )
                    )
                if assignee and first_response_at:
                    reply_at = first_response_at + timedelta(
                        minutes=random.randint(5, 60)
                    )
                    ticket_messages.append(
                        TicketMessage(
                            id=uuid.uuid4(),
                            ticket_id=t_id,
                            author_type="human",
                            author_id=assignee.id,
                            body=(
                                res_sum
                                if resolved_at
                                else "Looking into this for you now and checking gateway logs."
                            ),
                            is_internal=False,
                            created_at=reply_at,
                            updated_at=reply_at,
                        )
                    )
            await _add_in_batches(session, tickets)
            await _add_in_batches(session, ticket_messages)
            counts["tickets"] = len(tickets)
            counts["ticket_messages"] = len(ticket_messages)

            # 11. Conversations (25) & Messages
            conversations: list[Conversation] = []
            messages: list[Message] = []
            for idx in range(25):
                linked_ticket = (
                    tickets[idx]
                    if idx < len(tickets) and random.random() < 0.7
                    else None
                )
                cust_id = (
                    linked_ticket.customer_id
                    if linked_ticket
                    else (
                        random.choice(customers).id if random.random() < 0.85 else None
                    )
                )
                started_at = (
                    linked_ticket.created_at - timedelta(minutes=10)
                    if linked_ticket
                    else now - timedelta(days=random.randint(1, 30))
                )
                is_closed = linked_ticket is not None or random.random() < 0.6
                ended_at = (
                    started_at + timedelta(minutes=random.randint(5, 25))
                    if is_closed
                    else None
                )
                conv_id = uuid.uuid4()
                conversations.append(
                    Conversation(
                        id=conv_id,
                        customer_id=cust_id,
                        channel=random.choice(["chat", "web"]),
                        status="closed" if is_closed else "active",
                        ticket_id=linked_ticket.id if linked_ticket else None,
                        started_at=started_at,
                        ended_at=ended_at,
                        created_at=started_at,
                        updated_at=ended_at or started_at,
                    )
                )

                chat_turns = [
                    (
                        "user",
                        (
                            linked_ticket.description
                            if linked_ticket
                            else "Hi, I need help with my latest invoice."
                        ),
                    ),
                    (
                        "assistant",
                        "I can help with that. Let me check your account and recent billing records.",
                    ),
                    ("tool", '{"tool": "lookup_customer_billing", "status": "ok"}'),
                    (
                        "assistant",
                        (
                            linked_ticket.resolution_summary
                            if linked_ticket and linked_ticket.resolution_summary
                            else "I found your recent record and have escalated this to a specialist."
                        ),
                    ),
                ]
                for turn_idx, (role, content) in enumerate(chat_turns):
                    msg_time = started_at + timedelta(minutes=turn_idx + 1)
                    messages.append(
                        Message(
                            id=uuid.uuid4(),
                            conversation_id=conv_id,
                            role=role,
                            content=content,
                            metadata_={"turn": turn_idx + 1},
                            created_at=msg_time,
                            updated_at=msg_time,
                        )
                    )
            await _add_in_batches(session, conversations)
            await _add_in_batches(session, messages)
            counts["conversations"] = len(conversations)
            counts["messages"] = len(messages)

            # 12. KB Documents (20) & KB Chunks (with embeddings + search_vector)
            kb_documents: list[KBDocument] = []
            kb_chunks: list[KBChunk] = []
            chunk_embed_inputs: list[str] = []
            for idx in range(20):
                if idx < len(KB_TEMPLATES):
                    title, source_type, category, body = KB_TEMPLATES[idx]
                    ticket_ref = None
                    prod_ref = (
                        random.choice(products).id if random.random() < 0.7 else None
                    )
                elif resolved_tickets and idx < len(KB_TEMPLATES) + len(
                    resolved_tickets
                ):
                    t = resolved_tickets[idx - len(KB_TEMPLATES)]
                    title = f"Resolved Case: {t.subject}"
                    source_type = "resolved_ticket"
                    category = t.category or "general"
                    body = f"## Problem\n{t.description}\n\n## Investigation\n{t.ai_summary}\n\n## Resolution\n{t.resolution_summary}"
                    ticket_ref = t.id
                    prod_ref = None
                else:
                    prod = random.choice(products)
                    title = f"{prod.name} Getting Started Guide"
                    source_type = random.choice(["doc", "faq", "troubleshooting"])
                    category = prod.category or "general"
                    body = (
                        f"## {prod.name}\n{prod.description}\n\n"
                        "## Common Questions\n"
                        "Ensure your API key is active and your subscription status is `active`."
                    )
                    ticket_ref = None
                    prod_ref = prod.id

                slug = f"{title.lower().replace(' ', '-').replace(':', '').replace('#', '').replace('/', '-')[:60]}-{idx+1}"
                content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
                doc_created = now - timedelta(days=random.randint(5, 180))
                doc_id = uuid.uuid4()
                kb_documents.append(
                    KBDocument(
                        id=doc_id,
                        title=title[:255],
                        slug=slug,
                        source_type=source_type,
                        product_id=prod_ref,
                        category=category,
                        content=body,
                        url=f"https://docs.supportops.local/kb/{slug}",
                        version=1,
                        status="published" if idx < 18 else "draft",
                        content_hash=content_hash,
                        ticket_id=ticket_ref,
                        created_at=doc_created,
                        updated_at=doc_created,
                    )
                )

                # Split body into 2-3 chunks
                paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
                for c_idx, chunk_text in enumerate(paragraphs):
                    chunk_embed_inputs.append(
                        f"{title[:255]} ({category})\n\n{chunk_text}"
                    )
                    kb_chunks.append(
                        KBChunk(
                            id=uuid.uuid4(),
                            document_id=doc_id,
                            chunk_index=c_idx,
                            content=chunk_text,
                            token_count=max(5, len(chunk_text.split())),
                            embedding=None,
                            search_vector=func.to_tsvector("english", chunk_text),
                            metadata_={
                                "source_type": source_type,
                                "category": category,
                            },
                            created_at=doc_created,
                            updated_at=doc_created,
                        )
                    )

            vectors = await generate_embeddings(chunk_embed_inputs)
            for chunk, vec in zip(kb_chunks, vectors):
                chunk.embedding = vec

            await _add_in_batches(session, kb_documents)
            await _add_in_batches(session, kb_chunks)
            counts["kb_documents"] = len(kb_documents)
            counts["kb_chunks"] = len(kb_chunks)

            # 13. Audit Logs (~50)
            audit_logs: list[AuditLog] = []
            for t in tickets[:30]:
                audit_logs.append(
                    AuditLog(
                        id=uuid.uuid4(),
                        actor_type="ai_agent",
                        actor_id=None,
                        action="ticket.triaged",
                        entity_type="ticket",
                        entity_id=t.id,
                        payload={
                            "ticket_number": t.ticket_number,
                            "priority": t.priority,
                        },
                        created_at=t.created_at,
                        updated_at=t.created_at,
                    )
                )
            for ref in refunds[:20]:
                audit_logs.append(
                    AuditLog(
                        id=uuid.uuid4(),
                        actor_type="human",
                        actor_id=random.choice(agents).id,
                        action="refund.requested",
                        entity_type="refund",
                        entity_id=ref.id,
                        payload={
                            "amount": str(ref.amount),
                            "currency": ref.currency,
                            "status": ref.status,
                        },
                        created_at=ref.requested_at,
                        updated_at=ref.requested_at,
                    )
                )
            await _add_in_batches(session, audit_logs)
            counts["audit_logs"] = len(audit_logs)

    return counts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed SupportOps PostgreSQL database with Faker data."
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random/Faker seed for reproducibility (default: 42).",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear all existing rows in reverse dependency order before seeding.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    try:
        counts = await seed_database(seed=args.seed, reset=args.reset)
    finally:
        await engine.dispose()

    print("\nSeeded SupportOps database successfully:")
    print("-" * 36)
    total = 0
    for table_name, count in counts.items():
        print(f"  {table_name:<20} {count:>6}")
        total += count
    print("-" * 36)
    print(f"  {'TOTAL':<20} {total:>6}")


if __name__ == "__main__":
    asyncio.run(main())
