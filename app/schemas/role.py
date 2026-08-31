from typing import Annotated

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel, PositiveId

RoleColor = Annotated[str, Field(pattern=r"^#[0-9A-Fa-f]{6}$")]


class Role(ORMModel):
    role_id: PositiveId
    name: str = Field(max_length=50)
    color: RoleColor


class RoleCreateRequest(BaseModel):
    name: str = Field(max_length=50)
    color: RoleColor = "#2E7D32"


class RoleUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=50)
    color: RoleColor | None = None

    @model_validator(mode="after")
    def require_change(self) -> "RoleUpdateRequest":
        if self.name is None and self.color is None:
            raise ValueError("At least one role field is required")
        return self
