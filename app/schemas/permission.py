from pydantic import BaseModel, Field


class Permission(BaseModel):
    permission_id: int = Field(gt=0)
    name: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=255)

class PermissionCreateRequest(BaseModel):
    name: str = Field(max_length=100)
    description: str | None = Field(default=None, max_length=255)

class PermissionUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=255)