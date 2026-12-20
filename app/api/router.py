from fastapi import APIRouter

from app.api.routes.auth import auth_router
from app.api.routes.chat import chat_router

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(chat_router)
