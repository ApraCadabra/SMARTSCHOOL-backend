from pydantic import BaseModel, ConfigDict, Field


class ErrorResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    status_code: int = Field(alias="statusCode")
    message: str
    error: str | None = None
    code: str | None = None


class ValidationViolation(BaseModel):
    field: str
    message: str


class ValidationErrorResponse(ErrorResponse):
    violations: list[ValidationViolation] = Field(default_factory=list)


COMMON_ERROR_RESPONSES: dict[int, dict[str, object]] = {
    400: {"model": ErrorResponse, "description": "Bad request"},
    401: {
        "model": ErrorResponse,
        "description": "Authentication required or invalid",
    },
    403: {
        "model": ErrorResponse,
        "description": "Authenticated but not authorized",
    },
    404: {"model": ErrorResponse, "description": "Resource not found"},
    409: {
        "model": ErrorResponse,
        "description": "Business-rule or uniqueness conflict",
    },
    422: {
        "model": ValidationErrorResponse,
        "description": "Request validation failed",
    },
    500: {"model": ErrorResponse, "description": "Unexpected server error"},
}
