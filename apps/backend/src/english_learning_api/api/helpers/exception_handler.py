from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from english_learning_api.shared.exception import (
    ApplicationError,
    ConflictException,
    InfrastructureException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)


_STATUS_BY_EXCEPTION = {
    ValidationException: 422,
    NotFoundException: 404,
    UnauthorizedException: 401,
    ConflictException: 409,
    InfrastructureException: 502,
}


def map_exception(exc: Exception) -> int:
    """Return the HTTP status code for ``exc``."""
    for exc_type, status in _STATUS_BY_EXCEPTION.items():
        if isinstance(exc, exc_type):
            return status
    if isinstance(exc, ApplicationError):
        return 500
    return 500


async def _application_error_handler(request: Request, exc: Exception) -> JSONResponse:
    if isinstance(exc, ApplicationError):
        detail = str(exc)
    else:
        detail = "Internal Server Error"
    return JSONResponse(
        status_code=map_exception(exc),
        content={"detail": detail},
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register central exception handlers on ``app``."""
    app.add_exception_handler(ApplicationError, _application_error_handler)
    app.add_exception_handler(Exception, _application_error_handler)


def setup_exception_handlers(app: FastAPI) -> None:
    """Alias for :func:`register_exception_handlers`."""
    register_exception_handlers(app)


# Common aliases for compatibility with callers/tests.
add_exception_handlers = register_exception_handlers
setup_exception_handler = register_exception_handlers
http_exception_handler = _application_error_handler
application_exception_handler = _application_error_handler


__all__ = [
    "map_exception",
    "register_exception_handlers",
    "setup_exception_handlers",
    "add_exception_handlers",
    "setup_exception_handler",
    "http_exception_handler",
    "application_exception_handler",
]
