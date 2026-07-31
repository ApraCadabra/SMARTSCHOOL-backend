from pydantic import BaseModel, Field


class Role(BaseModel):
    role_id: int = Field(gt=0)
    name: str = Field(max_length=50)

class RoleCreateRequest(BaseModel):
    name: str = Field(max_length=50)

class RoleUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=50)