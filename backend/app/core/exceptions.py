from collections.abc import Awaitable, Callable
from http import HTTPStatus

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.logging import logger, route_template
from app.core.responses import ErrorDetails, ErrorResponse, ValidationIssue


class AppError(HTTPException):
    def __init__(
        self, status_code: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(status_code, detail=message, headers=headers)
        self.code = code


def authentication_required() -> AppError:
    return AppError(
        401, "authentication_required", "A valid bearer token is required.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def error_response(
    status_code: int,
    code: str,
    message: str,
    *,
    details: list[ValidationIssue] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    envelope = ErrorResponse(error=ErrorDetails(code=code, message=message, details=details))
    return JSONResponse(
        status_code=status_code, content=envelope.model_dump(exclude_none=True), headers=headers
    )


async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
    if isinstance(exc, AppError):
        return error_response(exc.status_code, exc.code, exc.detail, headers=exc.headers)
    if exc.status_code >= 500:
        return await handle_unexpected_error(request, exc)
    try:
        status = HTTPStatus(exc.status_code)
    except ValueError:
        status = None
    return error_response(
        exc.status_code,
        status.name.lower() if status else "http_error",
        status.phrase if status else "Request failed.",
        headers=exc.headers,
    )


async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        ValidationIssue(location=list(error["loc"]), code=error["type"])
        for error in exc.errors()
    ]
    return error_response(422, "validation_error", "Invalid request data.", details=details)


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("%s %s 500 (%s)", request.method, route_template(request), type(exc).__name__)
    return error_response(500, "internal_error", "An unexpected error occurred.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    @app.middleware("http")
    async def catch_unexpected_errors(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        try:
            return await call_next(request)
        except Exception as exc:
            return await handle_unexpected_error(request, exc)
