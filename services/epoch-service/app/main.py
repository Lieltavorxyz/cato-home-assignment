"""Epoch service: converts an ISO 8601 date to Unix epoch seconds."""

import os
from datetime import UTC, datetime

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import Config, load_config


class EpochRequest(BaseModel):
    date: str


class EpochResponse(BaseModel):
    epoch: int


def to_epoch(date: str) -> int:
    """Return whole seconds since 1970-01-01 UTC. Raises ValueError for an invalid date."""
    parsed = datetime.fromisoformat(date)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    # Drop the fraction first, so the result always rounds down.
    return int(parsed.replace(microsecond=0).timestamp())


def create_app(config: Config) -> FastAPI:
    app = FastAPI(title="Epoch Service")

    @app.post(config.endpoints.epoch)
    def epoch(request: EpochRequest) -> EpochResponse:
        try:
            return EpochResponse(epoch=to_epoch(request.date))
        except ValueError as error:
            raise HTTPException(
                status_code=400,
                detail="'date' must be a valid ISO 8601 date, for example 2026-06-15T10:00:00Z",
            ) from error

    @app.get(config.endpoints.health)
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # Every failure uses the same body: {"error": "<message>"}

    @app.exception_handler(RequestValidationError)
    def handle_invalid_body(_: Request, exc: RequestValidationError) -> JSONResponse:
        error = exc.errors()[0]
        if error["type"] == "json_invalid":
            message = "Request body is not valid JSON"
        elif error["loc"] == ("body",) and error["type"] != "missing":
            message = "Request body must be a JSON object, sent with Content-Type: application/json"
        else:
            field = ".".join(str(part) for part in error["loc"])
            message = f"Invalid request: {field}: {error['msg']}"
        return JSONResponse({"error": message}, status_code=400)

    @app.exception_handler(StarletteHTTPException)
    def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return JSONResponse({"error": exc.detail}, exc.status_code, headers=exc.headers)

    @app.exception_handler(Exception)
    def handle_unexpected_error(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse({"error": "Internal server error"}, status_code=500)

    return app


def main() -> None:
    config = load_config(os.getenv("CONFIG_FILE", "config.yaml"))
    uvicorn.run(
        create_app(config),
        host=config.server.host,
        port=config.server.port,
        log_level=config.log_level,
    )


if __name__ == "__main__":
    main()
