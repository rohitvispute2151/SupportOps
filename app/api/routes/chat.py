from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.schemas.chat import ChatRequestModel, ChatResponseModel

chat_router = APIRouter(prefix="/chat", tags=["Chat"])


@chat_router.post(
    "",
    response_model=ChatResponseModel,
    status_code=status.HTTP_200_OK,
    summary="Send a message to the SupportOps AI agent",
)
async def support_ops_chat(
    req: ChatRequestModel,
    db: AsyncSession = Depends(get_db),
) -> ChatResponseModel: ...
