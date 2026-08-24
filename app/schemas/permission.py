from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, PositiveId


class Permission(ORMModel):
    permission_id: PositiveId
    name: str = Field(max_length=100)


class PermissionCreateRequest(BaseModel):
    name: str = Field(max_length=100)


class PermissionUpdateRequest(BaseModel):
    name: str = Field(max_length=100)
