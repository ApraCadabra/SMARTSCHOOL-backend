from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.common import PositiveId


class JobState(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    VALIDATED = "VALIDATED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class JobAcceptedResponse(BaseModel):
    job_id: str
    status: JobState


class JobStatus(BaseModel):
    job_id: str
    status: JobState
    progress_percent: int | None = Field(default=None, ge=0, le=100)
    summary: dict[str, Any] | None = None
    errors: list[str] = Field(default_factory=list)


class StudentImportJobRequest(BaseModel):
    file: bytes
    academic_year_id: PositiveId
    dry_run: bool = True
