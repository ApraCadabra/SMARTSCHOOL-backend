from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, PositiveId


class Role(ORMModel):
    role_id: PositiveId
    name: str = Field(max_length=50)


class RoleCreateRequest(BaseModel):
    name: str = Field(max_length=50)


class RoleUpdateRequest(BaseModel):
    name: str = Field(max_length=50)
