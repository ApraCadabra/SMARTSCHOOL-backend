from pydantic import BaseModel, Field

from app.schemas.common import AtLeastOneFieldModel, PositiveId, Semester, SoftDeleteFields


class StudentGrade(SoftDeleteFields):
    student_grade_id: PositiveId
    grade_id: PositiveId
    student_id: PositiveId
    value: float = Field(ge=0)
    academic_year_id: PositiveId
    semester: Semester


class StudentGradeCreateRequest(BaseModel):
    grade_id: PositiveId
    student_id: PositiveId
    value: float = Field(ge=0)
    academic_year_id: PositiveId
    semester: Semester


class StudentGradeUpdateRequest(AtLeastOneFieldModel):
    value: float | None = Field(default=None, ge=0)
    semester: Semester | None = None


class BulkStudentGradeRequest(BaseModel):
    rows: list[StudentGradeCreateRequest] = Field(min_length=1)
