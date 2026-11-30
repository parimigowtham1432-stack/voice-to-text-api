"""API v1 master router aggregating all endpoints."""

from fastapi import APIRouter
from app.api.v1.endpoints import audio, live_audio, capabilities, health, models

api_v1_router = APIRouter()

# Register endpoints under /api/v1
api_v1_router.include_router(audio.router, prefix="/audio", tags=["Audio Translation & Transcription"])
api_v1_router.include_router(live_audio.router, prefix="/audio", tags=["Live Audio Streaming"])
api_v1_router.include_router(models.router, prefix="/models", tags=["Model Registry"])
api_v1_router.include_router(capabilities.router, prefix="", tags=["Capabilities"])
api_v1_router.include_router(health.router, prefix="", tags=["System Health"])
