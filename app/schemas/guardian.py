from pydantic import BaseModel, Field

class Guardian(BaseModel):
    guardian_id: int = Field(gt=0)
    user_id: int = Field(gt=0)

class GuardianCreateRequest(BaseModel):
    user_id: int = Field(gt=0)

class GuardianUpdateRequest(BaseModel):
    user_id: int | None = Field(default=None, gt=0)

