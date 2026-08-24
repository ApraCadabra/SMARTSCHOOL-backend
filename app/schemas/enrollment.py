"""Enrollment request and response schemas."""

from pydantic import BaseModel

from app.schemas.common import ORMModel, PositiveId


class Enrollment(ORMModel):
    enrollment_id: PositiveId
    student_id: PositiveId
    class_id: PositiveId


class EnrollmentCreateRequest(BaseModel):
    student_id: PositiveId
    class_id: PositiveId


class EnrollmentUpdateRequest(BaseModel):
    class_id: PositiveId
