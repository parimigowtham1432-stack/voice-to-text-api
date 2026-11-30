"""Application settings and environment configuration."""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings loaded from environment or .env file."""

    # Application
    APP_NAME: str = "universal-audio-translation"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Provider Configuration
    DEFAULT_AUDIO_PROVIDER: str = "gemini"

    # Google Gemini Settings
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    GEMINI_TIMEOUT_SECONDS: int = 60

    # Future Providers Configuration (Reserved)
    WHISPER_MODEL_SIZE: str = "base"
    WHISPER_DEVICE: str = "cpu"

    SEAMLESS_MODEL_NAME: str = "seamless-m4t-v2-large"
    SEAMLESS_DEVICE: str = "cpu"

    GOOGLE_APPLICATION_CREDENTIALS_PATH: Optional[str] = None

    # Audio Constraints
    MAX_AUDIO_SIZE_BYTES: int = 25 * 1024 * 1024  # 25 MB

    # Live Real-Time Streaming Configuration
    LIVE_PROVIDER: str = "gemini"
    GEMINI_LIVE_MODEL: str = "gemini-3.5-live-translate-preview"
    LIVE_AUDIO_SAMPLE_RATE: int = 16000
    LIVE_AUDIO_CHANNELS: int = 1
    LIVE_AUDIO_CHUNK_DURATION_MS: int = 100
    LIVE_MAX_SESSION_SECONDS: int = 600
    MAX_AUDIO_CHUNK_SIZE_BYTES: int = 65536  # 64 KB per chunk
    MAX_CONCURRENT_LIVE_SESSIONS: int = 20
    ALLOWED_ORIGINS: list[str] = ["*"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
