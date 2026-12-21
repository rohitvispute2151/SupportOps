from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.rate_limit import enforce_auth_rate_limit
from app.core.security import get_current_customer
from app.models.business import Customer
from app.schemas.auth import (
    CustomerMeResponse,
    SigninRequestModel,
    SignupRequestModel,
    TokenResponseModel,
)
from app.services.auth_service import (
    EmailAlreadyExistsError,
    InactiveAccountError,
    InvalidCredentialsError,
    authenticate_customer,
    register_customer,
)

auth_router = APIRouter(prefix="/auth", tags=["Auth"])


@auth_router.post(
    "/signup",
    response_model=TokenResponseModel,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_rate_limit)],
    summary="Register a new customer account and return a JWT access token",
)
async def signup_customer(
    req: SignupRequestModel,
    db: AsyncSession = Depends(get_db),
) -> TokenResponseModel:
    try:
        return await register_customer(
            db=db,
            email=req.email,
            password=req.password,
            full_name=req.full_name,
            phone=req.phone,
            company_name=req.company_name,
            country=req.country,
            timezone=req.timezone,
        )
    except EmailAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@auth_router.post(
    "/signin",
    response_model=TokenResponseModel,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(enforce_auth_rate_limit)],
    summary="Sign in with email and password and return a JWT access token",
)
async def signin_customer(
    req: SigninRequestModel,
    db: AsyncSession = Depends(get_db),
) -> TokenResponseModel:
    try:
        return await authenticate_customer(
            db=db,
            email=req.email,
            password=req.password,
        )
    except InvalidCredentialsError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc
    except InactiveAccountError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@auth_router.get(
    "/me",
    response_model=CustomerMeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get the currently authenticated customer",
)
async def get_me(
    current_customer: Customer = Depends(get_current_customer),
) -> CustomerMeResponse:
    return CustomerMeResponse(
        customer_id=current_customer.id,
        email=current_customer.email,
        full_name=current_customer.full_name,
        status=current_customer.status,
    )
