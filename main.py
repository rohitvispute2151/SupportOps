from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import v1_router
from app.api.routes.health import health_router
from app.core.config import settings
from app.core.logging import configure_logging, request_id_ctx

configure_logging(settings.LOG_LEVEL)
logger = logging.getLogger("SupportOps")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle management."""
    logger.info("Starting %s v%s", settings.APP_NAME, settings.APP_VERSION)

    yield

    logger.info("Shutting down SupportOps...")


app = FastAPI(
    title="SupportOps API",
    version=settings.APP_VERSION,
    description="SupportOps Agent is an AI-powered customer support assistant that autonomously investigates customer issues, finds relevant information, and takes appropriate support actions.",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    req_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    token = request_id_ctx.set(req_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.info(
            "%s %s -> %s (%.2fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        response.headers["X-Request-ID"] = req_id
        return response
    except Exception:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.exception(
            "Unhandled error on %s %s (%.2fms)",
            request.method,
            request.url.path,
            duration_ms,
        )
        raise
    finally:
        request_id_ctx.reset(token)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router)
app.include_router(v1_router)
