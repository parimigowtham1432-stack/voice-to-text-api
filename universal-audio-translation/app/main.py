"""FastAPI application entrypoint for Universal Audio Translation."""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.config import get_settings
from app.core.exceptions import AudioTranslationException
from app.schemas.common import ResponseMetadata, StandardResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("universal_audio_translation")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Lifespan context manager for startup and shutdown routines."""
    settings = get_settings()
    logger.info("Starting %s v%s in %s mode", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV)
    logger.info("Default AI Provider: %s (Gemini model: %s)", settings.DEFAULT_AUDIO_PROVIDER, settings.GEMINI_MODEL)
    logger.info("Live AI Provider: %s (Live model: %s)", settings.LIVE_PROVIDER, settings.GEMINI_LIVE_MODEL)
    yield
    logger.info("Shutting down %s...", settings.APP_NAME)


settings = get_settings()

app = FastAPI(
    title="Universal Audio Translation API",
    version=settings.APP_VERSION,
    description=(
        "Model-independent REST API for speech-to-text transcription and cross-lingual "
        "audio translation. Engineered with pluggable AI providers (Google Gemini, OpenAI Whisper, "
        "Meta SeamlessM4T, and Google Cloud Speech)."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception Handlers
@app.exception_handler(AudioTranslationException)
async def audio_translation_exception_handler(
    request: Request, exc: AudioTranslationException
) -> JSONResponse:
    """Handle domain-specific audio translation errors with standardized envelope."""
    logger.warning("Audio translation exception [%d]: %s", exc.status_code, exc.message)
    response_content = StandardResponse[None](
        success=False,
        data=None,
        error=exc.message,
        metadata=ResponseMetadata(),
    ).model_dump(mode="json")
    return JSONResponse(status_code=exc.status_code, content=response_content)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle standard HTTP exceptions with standardized envelope."""
    error_msg = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    response_content = StandardResponse[None](
        success=False,
        data=None,
        error=error_msg,
        metadata=ResponseMetadata(),
    ).model_dump(mode="json")
    return JSONResponse(status_code=exc.status_code, content=response_content)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handle validation errors with standardized envelope."""
    error_messages = []
    for err in exc.errors():
        loc = " -> ".join(str(l) for l in err.get("loc", []))
        msg = err.get("msg", "Invalid value")
        error_messages.append(f"{loc}: {msg}")
    formatted_error = "; ".join(error_messages)

    response_content = StandardResponse[None](
        success=False,
        data=None,
        error=f"Validation Error: {formatted_error}",
        metadata=ResponseMetadata(),
    ).model_dump(mode="json")
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content=response_content,
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all unhandled exceptions with standardized envelope."""
    logger.error("Unhandled server exception: %s", str(exc), exc_info=True)
    response_content = StandardResponse[None](
        success=False,
        data=None,
        error="Internal server error occurred while processing the request.",
        metadata=ResponseMetadata(),
    ).model_dump(mode="json")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response_content,
    )


# Include API v1 Router
app.include_router(api_v1_router, prefix="/api/v1")

# Mount web client if directory exists
import os
from fastapi.staticfiles import StaticFiles

web_client_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "clients", "web")
if os.path.isdir(web_client_dir):
    app.mount("/client", StaticFiles(directory=web_client_dir, html=True), name="web_client")


@app.get("/", include_in_schema=False)
async def root():
    """Root redirect / information endpoint."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "web_client": "/client",
        "live_websocket": "/api/v1/audio/live",
        "health": "/api/v1/health",
        "capabilities": "/api/v1/capabilities",
        "models": "/api/v1/models",
    }
