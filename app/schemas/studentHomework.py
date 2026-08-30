from pydantic import BaseModel

from app.schemas.common import ORMModel, PositiveId


class StudentHomework(ORMModel):
    student_homework_id: PositiveId
    homework_id: PositiveId
    student_id: PositiveId
    is_completed: bool


class StudentHomeworkUpdateRequest(BaseModel):
    is_completed: bool
