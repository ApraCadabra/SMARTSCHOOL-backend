from pydantic import BaseModel, EmailStr, Field

from app.schemas.guardian import Guardian
from app.schemas.teacher import Teacher
from app.schemas.user import  UserPublic

class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=255)

class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1, max_length=500)

class AuthTokenResponse(BaseModel):
    access_token: str = Field(min_length=1, max_length=500)
    token_type: str = Field(default="bearer", max_length=20)
    expires_in_seconds: int = Field(gt=0)
    user: UserPublic


class MeResponse(BaseModel):
    user: UserPublic
    permissions: list[str] = Field(default_factory=list)
    profile: Teacher | Guardian | None = Field(default=None)


