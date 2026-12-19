from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI

from app.api.router import v1_router
from app.core.config import settings

logger = logging.getLogger("SupportOps")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle management."""
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    yield

    logger.info("Shutting down SupportOps...")


app = FastAPI(
    title="SupportOps API",
    version=settings.APP_VERSION,
    description="SupportOps Agent is an AI-powered customer support assistant that autonomously investigates customer issues, finds relevant information, and takes appropriate support actions.",
    lifespan=lifespan,
)
app.include_router(v1_router)
