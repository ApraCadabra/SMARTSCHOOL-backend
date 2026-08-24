from pydantic import BaseModel

from app.schemas.common import PositiveId, SoftDeleteFields
from app.schemas.user import User


class Guardian(SoftDeleteFields):
    guardian_id: PositiveId
    user_id: PositiveId
    user: User | None = None


class GuardianCreateRequest(BaseModel):
    user_id: PositiveId


class GuardianUpdateRequest(BaseModel):
    user_id: PositiveId
