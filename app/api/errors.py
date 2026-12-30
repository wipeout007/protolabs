

"""Global exception handlers."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.exceptions import AppError
from app.core.logging import request_id_var

logger = logging.getLogger(__name__)

MAX_ERROR_DETAILS = 50


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = {
        "code": code,
        "message": message,
        "details": (details or [])[:MAX_ERROR_DETAILS],
        "request_id": request_id_var.get(),
    }
    return JSONResponse({"error": body}, status_code=status_code, headers=headers)


async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    logger.warning("Request rejected: %s (%d item(s))", exc.code, len(exc.details))
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


async def _handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    logger.warning("Request validation failed with %d error(s)", len(errors))

    if any(e["type"] == "json_invalid" for e in errors):
        return error_response(400, "MALFORMED_JSON", "Request body is not valid JSON")
    if any(tuple(e["loc"]) == ("body",) for e in errors):
        return error_response(400, "INVALID_REQUEST_BODY", "Body must be a JSON array of packages")

    # Only location and message are returned: submitted values are never echoed back.
    details = [
        {"field": ".".join(str(part) for part in e["loc"][1:]), "message": e["msg"]} for e in errors
    ]
    return error_response(422, "VALIDATION_ERROR", "One or more fields are invalid", details)


async def _handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
    status = HTTPStatus(exc.status_code)
    return error_response(status, status.name, status.phrase, headers=exc.headers)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, _handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(HTTPException, _handle_http_error)  # type: ignore[arg-type]
