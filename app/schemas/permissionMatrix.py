from pydantic import BaseModel, model_validator

from app.schemas.common import PositiveId


class RolePermissionsReplaceRequest(BaseModel):
    permission_ids: list[PositiveId]

    @model_validator(mode="after")
    def reject_duplicates(self) -> "RolePermissionsReplaceRequest":
        if len(self.permission_ids) != len(set(self.permission_ids)):
            raise ValueError("permission_ids must be unique")
        return self
