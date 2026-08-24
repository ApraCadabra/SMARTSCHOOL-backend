"""Application exceptions and FastAPI exception handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.error import ErrorResponse, ValidationErrorResponse, ValidationViolation

logger = logging.getLogger(__name__)


class ApplicationError(Exception):
    """Expected application error with an HTTP representation."""

    status_code = status.HTTP_400_BAD_REQUEST
    error = "Bad Request"
    headers: dict[str, str] | None = None

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class ConflictError(ApplicationError):
    status_code = status.HTTP_409_CONFLICT
    error = "Conflict"


class NotFoundError(ApplicationError):
    status_code = status.HTTP_404_NOT_FOUND
    error = "Not Found"


class ForbiddenError(ApplicationError):
    status_code = status.HTTP_403_FORBIDDEN
    error = "Forbidden"


class AuthenticationError(ApplicationError):
    status_code = status.HTTP_401_UNAUTHORIZED
    error = "Unauthorized"
    headers = {"WWW-Authenticate": "Bearer"}


class TooManyRequestsError(ApplicationError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    error = "Too Many Requests"


class ServiceUnavailableError(ApplicationError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error = "Service Unavailable"


def _error_content(
    status_code: int,
    message: str,
    *,
    error: str | None = None,
    code: str | None = None,
) -> dict[str, Any]:
    return ErrorResponse(
        statusCode=status_code,
        message=message,
        error=error,
        code=code,
    ).model_dump(mode="json", by_alias=True, exclude_none=True)


def register_exception_handlers(application: FastAPI) -> None:
    """Register one consistent JSON error format for the application."""

    @application.exception_handler(ApplicationError)
    async def application_error_handler(_: Request, exc: ApplicationError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_content(
                exc.status_code,
                exc.message,
                error=exc.error,
                code=exc.code,
            ),
            headers=exc.headers,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        violations = [
            ValidationViolation(
                field=".".join(str(part) for part in error["loc"]),
                message=error["msg"],
            )
            for error in exc.errors()
        ]
        payload = ValidationErrorResponse(
            statusCode=status.HTTP_422_UNPROCESSABLE_CONTENT,
            message="Request validation failed",
            error="Unprocessable Entity",
            code="VALIDATION_ERROR",
            violations=violations,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=payload.model_dump(mode="json", by_alias=True, exclude_none=True),
        )

    @application.exception_handler(HTTPException)
    async def http_error_handler(_: Request, exc: HTTPException) -> JSONResponse:
        message = exc.detail if isinstance(exc.detail, str) else "HTTP request failed"
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_content(exc.status_code, message),
            headers=exc.headers,
        )

    @application.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled application error",
            extra={"method": request.method, "path": request.url.path},
            exc_info=exc,
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_content(
                status.HTTP_500_INTERNAL_SERVER_ERROR,
                "Unexpected server error",
                error="Internal Server Error",
                code="INTERNAL_ERROR",
            ),
        )
