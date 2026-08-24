"""Schemas for service health endpoints."""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Liveness response; it deliberately does not query dependencies."""

    status: Literal["ok"]


class ReadinessResponse(BaseModel):
    """Readiness response returned after the database check succeeds."""

    status: Literal["ready"]
    database: Literal["ok"]
