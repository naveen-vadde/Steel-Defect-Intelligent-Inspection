"""Application errors and global handlers returning the standard error envelope."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("app.errors")


class AppError(Exception):
    status_code = 400
    error_code = "APP_ERROR"

    def __init__(self, message: str, error_code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if error_code:
            self.error_code = error_code
        if status_code:
            self.status_code = status_code


class InvalidImageError(AppError):
    status_code, error_code = 422, "INVALID_IMAGE"


class ImageProcessingError(AppError):
    status_code, error_code = 500, "IMAGE_PROCESSING_ERROR"


class ModelNotFoundError(AppError):
    status_code, error_code = 503, "MODEL_NOT_FOUND"


class InvalidModelError(AppError):
    status_code, error_code = 503, "INVALID_MODEL"


class InferenceError(AppError):
    status_code, error_code = 500, "INFERENCE_FAILURE"


class ReportError(AppError):
    status_code, error_code = 500, "REPORT_GENERATION_FAILED"


class CameraError(AppError):
    status_code, error_code = 422, "CAMERA_FRAME_ERROR"


class AuthError(AppError):
    status_code, error_code = 401, "AUTHENTICATION_FAILED"


class ForbiddenError(AppError):
    status_code, error_code = 403, "FORBIDDEN"


class NotFoundError(AppError):
    status_code, error_code = 404, "NOT_FOUND"


def _err(status: int, message: str, code: str, details=None) -> JSONResponse:
    body = {"success": False, "message": message, "error_code": code}
    if details:
        body["details"] = details
    return JSONResponse(status_code=status, content=body)


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def _app(_: Request, exc: AppError):
        if exc.status_code >= 500:
            log.error("event=app_error code=%s msg=%s", exc.error_code, exc.message)
        return _err(exc.status_code, exc.message, exc.error_code)

    @app.exception_handler(RequestValidationError)
    async def _val(_: Request, exc: RequestValidationError):
        details = [{"field": ".".join(str(x) for x in e["loc"][1:]), "issue": e["msg"]} for e in exc.errors()]
        return _err(422, "Request validation failed", "VALIDATION_ERROR", details)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        return _err(exc.status_code, str(exc.detail), f"HTTP_{exc.status_code}")

    @app.exception_handler(SQLAlchemyError)
    async def _db(_: Request, exc: SQLAlchemyError):
        log.error("event=database_error type=%s", type(exc).__name__)
        return _err(500, "A database error occurred", "DATABASE_ERROR")

    @app.exception_handler(Exception)
    async def _any(_: Request, exc: Exception):
        log.exception("event=unhandled_error type=%s", type(exc).__name__)
        return _err(500, "An unexpected error occurred", "INTERNAL_ERROR")
