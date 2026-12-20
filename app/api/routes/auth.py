from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.security import create_access_token
from app.models.business import Customer
from app.schemas.auth import TokenRequestModel, TokenResponseModel

auth_router = APIRouter(prefix="/auth", tags=["Auth"])


@auth_router.post(
    "/token",
    response_model=TokenResponseModel,
    status_code=status.HTTP_200_OK,
    summary="Issue a JWT access token for an active customer",
)
async def issue_customer_token(
    req: TokenRequestModel,
    db: AsyncSession = Depends(get_db),
) -> TokenResponseModel:
    stmt = select(Customer).where(Customer.email == req.email)
    customer = (await db.execute(stmt)).scalar_one_or_none()
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid customer credentials.",
        )
    if customer.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer account is not active.",
        )

    token = create_access_token(customer_id=customer.id, email=customer.email)
    return TokenResponseModel(
        access_token=token,
        customer_id=customer.id,
    )
