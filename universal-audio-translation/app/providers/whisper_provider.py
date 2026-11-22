"""Whisper AI Provider stub preparing for future OpenAI / faster-whisper integration."""

from typing import Any, Dict, Optional
from app.core.exceptions import ProviderNotAvailableError
from app.interfaces.provider import BaseAudioProvider
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import ProviderCapabilityInfo


class WhisperProvider(BaseAudioProvider):
    """Provider architecture for OpenAI Whisper / Faster-Whisper.

    Designed for clean plug-in integration for local or hosted Whisper inference.
    """

    def __init__(self, model_size: str = "base", device: str = "cpu"):
        self._model_size = model_size
        self._device = device

    @property
    def provider_id(self) -> str:
        return "whisper"

    @property
    def display_name(self) -> str:
        return f"OpenAI Whisper ({self._model_size})"

    @property
    def default_model(self) -> str:
        return f"whisper-{self._model_size}"

    def is_available(self) -> bool:
        """Returns False until local Whisper dependencies and model weights are installed."""
        return False

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranscriptionData:
        raise ProviderNotAvailableError(
            "Whisper provider is planned and not yet configured with local runtime dependencies."
        )

    async def translate(
        self,
        audio_bytes: bytes,
        mime_type: str,
        target_language: str,
        source_language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranslationData:
        raise ProviderNotAvailableError(
            "Whisper provider is planned and not yet configured with local runtime dependencies."
        )

    def get_capabilities(self) -> ProviderCapabilityInfo:
        return ProviderCapabilityInfo(
            provider_id=self.provider_id,
            display_name=self.display_name,
            is_available=self.is_available(),
            supported_tasks=["transcribe", "translate"],
            supported_audio_formats=["audio/wav", "audio/mp3", "audio/ogg", "audio/flac"],
            supported_languages=["en", "multilingual-99-languages"],
            features={
                "direct_speech_to_translation": True,
                "language_auto_detection": True,
                "word_level_timestamps": True,
                "local_offline_inference": True,
            },
        )

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "planned",
            "provider": self.provider_id,
            "model": self.default_model,
            "is_available": False,
            "message": "Whisper provider is registered for future expansion",
        }
