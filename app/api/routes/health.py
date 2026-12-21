import asyncio
import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db

logger = logging.getLogger("SupportOps.routes.health")

health_router = APIRouter(prefix="/health", tags=["Health"])


@health_router.get(
    "/live",
    status_code=status.HTTP_200_OK,
    summary="Liveness probe",
)
async def liveness() -> dict[str, str]:
    """Return 200 OK when the API process is alive."""
    return {"status": "alive"}


@health_router.get(
    "/ready",
    status_code=status.HTTP_200_OK,
    summary="Readiness probe",
)
async def readiness(db: AsyncSession = Depends(get_db)) -> JSONResponse:
    """Verify PostgreSQL connectivity before marking the API ready to serve traffic."""
    try:
        await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=3.0)
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "ready", "database": "ok"},
        )
    except Exception as exc:
        logger.warning("Readiness check failed: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "database": "unavailable"},
        )
