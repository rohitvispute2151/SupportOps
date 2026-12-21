import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.business import Customer
from app.schemas.auth import TokenResponseModel


class EmailAlreadyExistsError(Exception):
    """Raised when registering with an already-taken email."""


class InvalidCredentialsError(Exception):
    """Raised when email or password verification fails."""


class InactiveAccountError(Exception):
    """Raised when the customer account is not active."""


async def register_customer(
    db: AsyncSession,
    email: str,
    password: str,
    full_name: str,
    phone: Optional[str] = None,
    company_name: Optional[str] = None,
    country: Optional[str] = None,
    timezone: Optional[str] = None,
) -> TokenResponseModel:
    """Create a new active Customer with a scrypt-hashed password and return a JWT."""
    normalized_email = email.strip().lower()
    existing = (
        await db.execute(select(Customer).where(Customer.email == normalized_email))
    ).scalar_one_or_none()
    if existing is not None:
        raise EmailAlreadyExistsError("An account with this email already exists.")

    customer = Customer(
        id=uuid.uuid4(),
        email=normalized_email,
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        phone=phone,
        company_name=company_name,
        country=country,
        timezone=timezone,
        status="active",
    )
    db.add(customer)
    await db.commit()
    await db.refresh(customer)

    token = create_access_token(customer_id=customer.id, email=customer.email)
    return TokenResponseModel(
        access_token=token,
        customer_id=customer.id,
        email=customer.email,
        full_name=customer.full_name,
    )


async def authenticate_customer(
    db: AsyncSession,
    email: str,
    password: str,
) -> TokenResponseModel:
    """Verify email/password and active status, then return a JWT."""
    normalized_email = email.strip().lower()
    customer = (
        await db.execute(select(Customer).where(Customer.email == normalized_email))
    ).scalar_one_or_none()
    if customer is None or not verify_password(password, customer.password_hash):
        raise InvalidCredentialsError("Invalid email or password.")
    if customer.status != "active":
        raise InactiveAccountError("Customer account is not active.")

    token = create_access_token(customer_id=customer.id, email=customer.email)
    return TokenResponseModel(
        access_token=token,
        customer_id=customer.id,
        email=customer.email,
        full_name=customer.full_name,
    )
