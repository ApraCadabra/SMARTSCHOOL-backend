from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, PositiveId


class AttachmentTable(StrEnum):
    STUDENTS = "students"
    HOMEWORKS = "homeworks"
    STUDENT_HOMEWORKS = "student_homeworks"
    EXAMS = "exams"
    STUDENT_GRADES = "student_grades"
    ATTENDANCE_EXCEPTIONS = "attendance_exceptions"


class Attachment(ORMModel):
    attachment_id: PositiveId
    table_name: str = Field(max_length=100)
    foreign_key_id: PositiveId
    path: str
    original_name: str = Field(max_length=255)
    stored_name: str = Field(max_length=255)
    mime_type: str = Field(max_length=100)
    size: int = Field(ge=0)
    user_id: PositiveId
    created_at: datetime


class AttachmentTarget(BaseModel):
    table_name: AttachmentTable
    foreign_key_id: PositiveId
