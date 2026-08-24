from datetime import date as Date

from pydantic import BaseModel

from app.schemas.common import AtLeastOneFieldModel, PositiveId, Semester, SoftDeleteFields


class Exam(SoftDeleteFields):
    exam_id: PositiveId
    grade_id: PositiveId
    date: Date
    semester: Semester
    academic_year_id: PositiveId


class ExamCreateRequest(BaseModel):
    grade_id: PositiveId
    date: Date
    semester: Semester
    academic_year_id: PositiveId


class ExamUpdateRequest(AtLeastOneFieldModel):
    grade_id: PositiveId | None = None
    date: Date | None = None
    semester: Semester | None = None
    academic_year_id: PositiveId | None = None
