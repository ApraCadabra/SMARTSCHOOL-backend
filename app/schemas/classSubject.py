from pydantic import BaseModel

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
