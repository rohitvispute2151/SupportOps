from uuid import UUID

from pydantic import BaseModel, Field


class TokenRequestModel(BaseModel):
    email: str = Field(..., min_length=3)


class TokenResponseModel(BaseModel):
    access_token: str
    token_type: str = "bearer"
    customer_id: UUID
