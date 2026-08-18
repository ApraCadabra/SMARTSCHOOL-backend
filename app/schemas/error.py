from pydantic import BaseModel, Field

from app.schemas.api import ApiMeta

class ErrorResponse(BaseModel):
    code: int = Field(gt=0)
    message: str = Field(max_length=255)
    details: str = Field(max_length=500, default=None)
    meta: ApiMeta

class ValidationViolation(BaseModel):
    field: str = Field(max_length=100)
    message: str = Field(max_length=255)
    rule: str = Field(max_length=100)

class ValidationErrorResponse(ErrorResponse):
    violations: list[ValidationViolation] = Field(default_factory=list)