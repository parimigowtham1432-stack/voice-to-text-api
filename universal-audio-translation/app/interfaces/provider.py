"""Common abstract AI provider interface for audio transcription and translation."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import ProviderCapabilityInfo


class BaseAudioProvider(ABC):
    """Abstract interface that all speech/translation AI providers must implement.

    Ensures strict model independence across all API endpoints.
    """

    @property
    @abstractmethod
    def provider_id(self) -> str:
        """Return the unique machine identifier of the provider (e.g., 'gemini')."""
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """Return human-readable provider name (e.g., 'Google Gemini')."""
        pass

    @property
    @abstractmethod
    def default_model(self) -> str:
        """Return the active or default model name for this provider."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check whether the provider is configured and available for requests."""
        pass

    @abstractmethod
    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranscriptionData:
        """Transcribe speech in the given audio bytes into text.

        Args:
            audio_bytes: Raw bytes of the audio file.
            mime_type: MIME type of the audio (e.g. 'audio/wav', 'audio/mp3').
            language: Optional source language hint/specification.
            **kwargs: Additional provider-specific parameters if any.

        Returns:
            TranscriptionData containing transcribed text and metadata.
        """
        pass

    @abstractmethod
    async def translate(
        self,
        audio_bytes: bytes,
        mime_type: str,
        target_language: str,
        source_language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranslationData:
        """Translate speech in the given audio bytes directly into the target language.

        Args:
            audio_bytes: Raw bytes of the audio file.
            mime_type: MIME type of the audio.
            target_language: Target language for translation (e.g., 'Spanish', 'Hindi', 'en').
            source_language: Optional source language if known.
            **kwargs: Additional provider-specific parameters.

        Returns:
            TranslationData containing translated text and metadata.
        """
        pass

    @abstractmethod
    def get_capabilities(self) -> ProviderCapabilityInfo:
        """Return capabilities schema for this provider."""
        pass

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Perform a health and connectivity check for this provider."""
        pass
