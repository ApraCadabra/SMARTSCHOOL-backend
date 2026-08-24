from pydantic import BaseModel, model_validator

from app.schemas.common import AtLeastOneFieldModel, ORMModel, PositiveId


class ClassSubject(ORMModel):
    class_subject_id: PositiveId
    class_id: PositiveId
    subject_id: PositiveId
    teacher_id: PositiveId


class ClassSubjectCreateRequest(BaseModel):
    class_id: PositiveId
    subject_id: PositiveId
    teacher_id: PositiveId


class ClassSubjectUpdateRequest(AtLeastOneFieldModel):
    class_id: PositiveId | None = None
    subject_id: PositiveId | None = None
    teacher_id: PositiveId | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "ClassSubjectUpdateRequest":
        for field_name in ("class_id", "subject_id", "teacher_id"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
