from fastapi import APIRouter

from app.api.routes.auth import auth_router
from app.api.routes.chat import chat_router, feedback_router
from app.api.routes.console import console_router
from app.api.routes.conversations import conversations_router
from app.api.routes.tickets import tickets_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(chat_router)
v1_router.include_router(feedback_router)
v1_router.include_router(conversations_router)
v1_router.include_router(tickets_router)
# v1_router.include_router(console_router)
