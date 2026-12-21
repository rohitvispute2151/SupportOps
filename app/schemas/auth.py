from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SignupRequestModel(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = Field(default=None, max_length=50)
    company_name: Optional[str] = Field(default=None, max_length=255)
    country: Optional[str] = Field(default=None, max_length=100)
    timezone: Optional[str] = Field(default=None, max_length=100)


class SigninRequestModel(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponseModel(BaseModel):
    access_token: str
    token_type: str = "bearer"
    customer_id: UUID
    email: str
    full_name: str


class CustomerMeResponse(BaseModel):
    customer_id: UUID
    email: str
    full_name: str
    status: str
