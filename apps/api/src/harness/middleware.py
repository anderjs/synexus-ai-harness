import secrets
from collections.abc import Awaitable, Callable
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .constants.server import ORIGIN
from .domain import HarnessError
from .safety import redact


def register_middleware(app: FastAPI, token: str) -> None:
    @app.middleware("http")
    async def security(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = str(uuid4())
        if request.headers.get("origin", ORIGIN) != ORIGIN or not secrets.compare_digest(
            request.headers.get("x-snx-session", "").encode(), token.encode()
        ):
            response = JSONResponse({"error": "Local session required"}, 403)
        else:
            response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(HarnessError)
    async def failure(_: Request, exc: HarnessError) -> JSONResponse:
        return JSONResponse({"error": redact(str(exc))}, 409)

    @app.exception_handler(RequestValidationError)
    @app.exception_handler(ValueError)
    async def invalid(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse({"error": "Invalid request parameters"}, 422)
