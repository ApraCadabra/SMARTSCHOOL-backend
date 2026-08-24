from pydantic import BaseModel

from app.schemas.common import PositiveId, SoftDeleteFields
from app.schemas.user import User


class Teacher(SoftDeleteFields):
    teacher_id: PositiveId
    user_id: PositiveId
    user: User | None = None


class TeacherCreateRequest(BaseModel):
    user_id: PositiveId


class TeacherUpdateRequest(BaseModel):
    user_id: PositiveId
