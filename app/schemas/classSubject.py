from pydantic import BaseModel, Field


class ClassSubject(BaseModel):
    class_subject_id: int = Field(gt=0)
    class_id: int = Field(gt=0)
    subject_id: int = Field(gt=0)
    teacher_id: int = Field(gt=0)

class ClassSubjectCreateRequest(BaseModel):
    class_id: int = Field(gt=0)
    subject_id: int = Field(gt=0)
    teacher_id: int = Field(gt=0)
class ClassSubjectUpdateRequest(BaseModel):
    class_id: int | None = Field(default=None, gt=0)
    subject_id: int | None = Field(default=None, gt=0)
    teacher_id: int | None = Field(default=None, gt=0)