from pydantic import BaseModel, model_validator

from app.schemas.common import ORMModel, PositiveId


class TeacherAvailability(ORMModel):
    teacher_id: PositiveId
    session_id: PositiveId


class TeacherAvailabilityReplaceRequest(BaseModel):
    session_ids: list[PositiveId]

    @model_validator(mode="after")
    def reject_duplicates(self) -> "TeacherAvailabilityReplaceRequest":
        if len(self.session_ids) != len(set(self.session_ids)):
            raise ValueError("session_ids must be unique")
        return self
