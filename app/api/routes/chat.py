import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents import run_support_agent, run_support_agent_stream
from app.core.db import get_db
from app.core.exceptions import (
    LLMServiceError,
    SupportAgentError,
    UnauthorizedAccessError,
)
from app.core.rate_limit import enforce_chat_rate_limit
from app.core.security import get_current_customer
from app.models.business import Customer
from app.schemas.chat import ChatRequestModel, ChatResponseModel, FeedbackRequestModel
from app.services.audit_service import log_agent_action

logger = logging.getLogger("SupportOps.routes.chat")

chat_router = APIRouter(prefix="/chat", tags=["Chat"])
feedback_router = APIRouter(prefix="/feedback", tags=["Feedback"])


@chat_router.post(
    "",
    response_model=ChatResponseModel,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(enforce_chat_rate_limit)],
    summary="Send a message to the SupportOps AI agent",
)
async def support_ops_chat(
    req: ChatRequestModel,
    request: Request,
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> ChatResponseModel | StreamingResponse:
    idempotency_key = req.idempotency_key or request.headers.get("idempotency-key")
    accept = request.headers.get("accept", "").lower()
    if "text/event-stream" in accept:
        return StreamingResponse(
            run_support_agent_stream(
                input_text=req.input_text,
                customer_id=current_customer.id,
                conversation_id=req.conversation_id,
                channel=req.channel,
                idempotency_key=idempotency_key,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        return await run_support_agent(
            db=db,
            input_text=req.input_text,
            customer_id=current_customer.id,
            conversation_id=req.conversation_id,
            channel=req.channel,
            idempotency_key=idempotency_key,
        )
    except UnauthorizedAccessError as exc:
        logger.warning(
            "Unauthorized resource access in /chat (customer_id=%s, conversation_id=%s)",
            current_customer.id,
            req.conversation_id,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc) or "Resource not found.",
        ) from exc
    except LLMServiceError as exc:
        logger.error("LLM service error in /chat: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI support service is temporarily unavailable. Please try again shortly.",
        ) from exc
    except IntegrityError as exc:
        logger.warning(
            "Integrity error in /chat (customer_id=%s): %s", current_customer.id, exc
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid conversation reference.",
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


@feedback_router.post(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Record thumbs up/down feedback on an assistant message",
)
async def submit_feedback(
    req: FeedbackRequestModel,
    current_customer: Customer = Depends(get_current_customer),
    db: AsyncSession = Depends(get_db),
) -> None:
    await log_agent_action(
        db=db,
        actor_type="customer",
        actor_id=current_customer.id,
        action="message.feedback",
        entity_type="message",
        entity_id=req.message_id,
        payload={"rating": req.rating},
    )
    await db.commit()
