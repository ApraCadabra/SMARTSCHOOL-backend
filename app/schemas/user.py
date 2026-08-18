from pydantic import BaseModel, EmailStr, Field

class UserPublic(BaseModel):
    user_id: int = Field(gt=0)
    role_id: int = Field(gt=0)
    email: EmailStr = Field(max_length=255)
    phone_number: str | None = Field(max_length=30, default=None)
    name: str = Field(max_length=150)

class User(UserPublic):
    password: str = Field(min_length=8, max_length=255, write_only=True)

class UserCreateRequest(BaseModel):
    role_id: int = Field(gt=0)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=255)
    phone_number: str | None = Field(max_length=30, default=None)
    name: str = Field(max_length=150)

class UserUpdateRequest(BaseModel):
    role_id: int | None = Field(gt=0, default=None)
    email: EmailStr | None = Field(max_length=255, default=None)
    phone_number: str | None = Field(max_length=30, default=None)
    name: str | None = Field(max_length=150, default=None)

class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=8, max_length=255)
    new_password: str = Field(min_length=8, max_length=255)