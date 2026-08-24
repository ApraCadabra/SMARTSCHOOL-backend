from pydantic import BaseModel, EmailStr, Field

from app.schemas.role import Role
from app.schemas.user import User


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=1)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str
    expires_in_seconds: int = Field(gt=0)
    user: User


class MeResponse(BaseModel):
    user: User
    role: Role
    permissions: list[str]
