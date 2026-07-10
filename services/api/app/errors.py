from typing import Any
from uuid import uuid4

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        fields: list[dict[str, str]] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.fields = fields
        super().__init__(message)


def request_id_from(request: Request) -> str:
    return getattr(request.state, "request_id", None) or str(uuid4())


def error_payload(
    *,
    code: str,
    message: str,
    request_id: str,
    fields: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "fields": fields,
            "request_id": request_id,
        }
    }


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(
            code=exc.code,
            message=exc.message,
            request_id=request_id_from(request),
            fields=exc.fields,
        ),
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    detail = exc.detail
    if isinstance(detail, dict) and "code" in detail and "message" in detail:
        code = str(detail["code"])
        message = str(detail["message"])
        fields = detail.get("fields")
    else:
        code = {
            404: "not_found",
            405: "method_not_allowed",
            409: "conflict",
            422: "validation_error",
            502: "upstream_error",
            504: "upstream_timeout",
        }.get(exc.status_code, "http_error")
        message = detail if isinstance(detail, str) else "Request failed"
        fields = None

    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(
            code=code,
            message=message,
            request_id=request_id_from(request),
            fields=fields,
        ),
        headers=getattr(exc, "headers", None),
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    fields: list[dict[str, str]] = []
    for err in exc.errors():
        loc = err.get("loc", ())
        parts = [str(part) for part in loc if part not in {"body", "query", "path", "header"}]
        field = ".".join(parts) if parts else "request"
        fields.append({"field": field, "message": err.get("msg", "Invalid value")})

    return JSONResponse(
        status_code=422,
        content=error_payload(
            code="validation_error",
            message="Request validation failed",
            request_id=request_id_from(request),
            fields=fields,
        ),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=error_payload(
            code="internal_error",
            message="An unexpected error occurred",
            request_id=request_id_from(request),
        ),
    )
