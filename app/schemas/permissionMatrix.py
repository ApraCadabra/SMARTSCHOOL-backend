from pydantic import BaseModel, Field


class PermissionMatrixEntry(BaseModel):
    permission_id: int = Field(gt=0)
    role_id: int = Field(gt=0)

class PermissionMatrixEntryCreateRequest(BaseModel):
    permission_id: int = Field(gt=0)
    role_id: int = Field(gt=0)