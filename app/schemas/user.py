from pydantic import BaseModel, EmailStr, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class User(SoftDeleteFields):
    """Public user representation; password hashes are never schema fields."""

    user_id: PositiveId
    role_id: PositiveId
    email: EmailStr = Field(max_length=254)
    phone_number: str | None = Field(default=None, max_length=32)
    name: str = Field(max_length=150)


UserPublic = User


class UserCreateRequest(BaseModel):
    role_id: PositiveId
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    phone_number: str | None = Field(default=None, max_length=32)
    name: str = Field(max_length=150)


class UserUpdateRequest(AtLeastOneFieldModel):
    role_id: PositiveId | None = None
    email: EmailStr | None = Field(default=None, max_length=254)
    phone_number: str | None = Field(default=None, max_length=32)
    name: str | None = Field(default=None, max_length=150)

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "UserUpdateRequest":
        for field_name in ("role_id", "email", "name"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
