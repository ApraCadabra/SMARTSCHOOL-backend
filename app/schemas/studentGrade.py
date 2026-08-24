from pydantic import BaseModel, Field, model_validator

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

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "StudentGradeUpdateRequest":
        for field_name in ("value", "semester"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self


class BulkStudentGradeRequest(BaseModel):
    rows: list[StudentGradeCreateRequest] = Field(min_length=1)

    @model_validator(mode="after")
    def reject_duplicate_identities(self) -> "BulkStudentGradeRequest":
        identities = {
            (row.grade_id, row.student_id, row.academic_year_id, row.semester) for row in self.rows
        }
        if len(identities) != len(self.rows):
            raise ValueError("rows must not contain duplicate student grade identities")
        return self
