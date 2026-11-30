"""API v1 endpoints initialization."""

from app.api.v1.endpoints import audio, capabilities, health, models, live_audio

__all__ = [
    "audio",
    "capabilities",
    "health",
    "models",
    "live_audio",
]
