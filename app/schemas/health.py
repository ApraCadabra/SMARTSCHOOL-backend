"""Schemas for service health endpoints."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str = Literal["ok", "degraded", "unhealthy"]
    db: str = Literal["ok", "degraded", "unhealthy"]
    cache: str = Literal["ok", "degraded", "unhealthy"]
    version: str
