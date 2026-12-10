"""ClovePulse FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from app.api.routes import router
from app.core.config import get_settings
from app.db.database import connect
from app.models.schemas import HealthResponse
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize local persistence before the service accepts requests."""
    with connect():
        pass
    if settings.seed_synthetic_demo_data:
        from app.services.demo_data import initialize_demo_data

        initialize_demo_data()
    yield


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Synthetic review analytics prototype. Not affiliated with Clove Dental.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def structured_error(request: Request, exc: Exception) -> JSONResponse:
    logging.getLogger(__name__).exception("Unhandled API error on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "An unexpected server error occurred",
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return validation issues in the API's consistent error envelope."""
    del request
    messages = [
        ".".join(str(part) for part in issue.get("loc", ())) + ": " + issue["msg"]
        for issue in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error", "message": "; ".join(messages)}},
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    """Normalize expected HTTP failures into the same safe JSON envelope."""
    del request
    detail = exc.detail
    message = (
        detail.get("message", "Request failed")
        if isinstance(detail, dict)
        else str(detail)
    )
    error: dict[str, object] = {"code": f"http_{exc.status_code}", "message": message}
    if isinstance(detail, dict) and "columns" in detail:
        error["details"] = {"columns": detail["columns"]}
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": error},
        headers=exc.headers,
    )


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(router)
