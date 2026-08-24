"""Service health endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ServiceUnavailableError
from app.db.session import get_db
from app.schemas.health import HealthResponse, ReadinessResponse

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthResponse, openapi_extra={"security": []})
async def health_check() -> HealthResponse:
    """Report whether the API process is available."""
    return HealthResponse(status="ok")


@router.get("/readiness", response_model=ReadinessResponse, openapi_extra={"security": []})
async def readiness_check(
    session: Annotated[AsyncSession, Depends(get_db)],
) -> ReadinessResponse:
    """Report whether the process can reach its database."""
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise ServiceUnavailableError(
            "Database is unavailable",
            code="DATABASE_UNAVAILABLE",
        ) from exc
    return ReadinessResponse(status="ready", database="ok")
