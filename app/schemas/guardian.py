from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import PositiveId, SoftDeleteFields
from app.schemas.user import User


class Guardian(SoftDeleteFields):
    guardian_id: PositiveId
    user_id: PositiveId
    user: User | None = None


class GuardianCreateRequest(BaseModel):
    user_id: PositiveId


class GuardianUserCreateRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    phone_number: str | None = Field(default=None, max_length=32)
    name: str = Field(max_length=150)


class GuardianUpdateRequest(BaseModel):
    user_id: PositiveId
