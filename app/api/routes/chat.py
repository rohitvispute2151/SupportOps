import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import run_support_agent
from app.agents.support_agent import LLMServiceError, SupportAgentError
from app.core.db import get_db
from app.schemas.chat import ChatRequestModel, ChatResponseModel

logger = logging.getLogger("SupportOps.routes.chat")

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
) -> ChatResponseModel:
    try:
        return await run_support_agent(
            db=db,
            input_text=req.input_text,
            customer_id=req.customer_id,
            conversation_id=req.conversation_id,
            channel=req.channel,
        )
    except LLMServiceError as exc:
        logger.error("LLM service error in /chat: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI support service is temporarily unavailable. Please try again shortly.",
        ) from exc
    except IntegrityError as exc:
        logger.warning("Integrity error in /chat (customer_id=%s): %s", req.customer_id, exc)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid customer_id or conversation reference.",
        ) from exc
    except SQLAlchemyError as exc:
        logger.exception("Database error in /chat")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A database error occurred while processing your request.",
        ) from exc
    except SupportAgentError as exc:
        logger.exception("Agent error in /chat")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Support agent failed to process your request.",
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Unexpected error in /chat")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred.",
        ) from exc
