"""Every error the API returns has the same shape:

{"error": {"code": "not_found", "message": "...", "request_id": "..."}}

Apps decide what to show from `code`; `message` is for developers.
"""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from raaey_api.logs import request_id_var

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Raise this for any expected problem."""

    def __init__(
        self, status: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.headers = headers or {}


def error_response(status: int, code: str, message: str, **extra: Any) -> JSONResponse:
    error = {"code": code, "message": message, "request_id": request_id_var.get(), **extra}
    return JSONResponse({"error": error}, status_code=status)


async def _api_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)  # noqa: S101
    response = error_response(exc.status, exc.code, exc.message)
    response.headers.update(exc.headers)
    return response


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, HTTPException)  # noqa: S101
    status = HTTPStatus(exc.status_code)
    response = error_response(status, status.name.lower(), status.phrase)
    response.headers.update(exc.headers or {})
    return response


async def _invalid_request(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    # Name the wrong fields, but never repeat what was sent: it may be a code.
    fields = [
        {"field": ".".join(str(part) for part in e["loc"]), "problem": e["type"]}
        for e in exc.errors()
    ]
    return error_response(422, "invalid_request", "Some fields are not valid", fields=fields)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid_request)
