"""Google Cloud Speech AI Provider stub preparing for Google Cloud Speech-to-Text integration."""

from typing import Any, Dict, Optional
from app.core.exceptions import ProviderNotAvailableError
from app.interfaces.provider import BaseAudioProvider
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import ProviderCapabilityInfo


class GoogleSpeechProvider(BaseAudioProvider):
    """Provider architecture for Google Cloud Speech-to-Text & Google Cloud Translation.

    Prepared for enterprise Google Cloud service account authentication and processing.
    """

    def __init__(self, credentials_path: Optional[str] = None):
        self._credentials_path = credentials_path

    @property
    def provider_id(self) -> str:
        return "google_speech"

    @property
    def display_name(self) -> str:
        return "Google Cloud Speech-to-Text"

    @property
    def default_model(self) -> str:
        return "chirp_2"

    def is_available(self) -> bool:
        """Returns True if Google Cloud service account credentials path is configured."""
        return bool(self._credentials_path)

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranscriptionData:
        raise ProviderNotAvailableError(
            "Google Cloud Speech provider is planned and requires GOOGLE_APPLICATION_CREDENTIALS."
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
            "Google Cloud Speech provider is planned and requires GOOGLE_APPLICATION_CREDENTIALS."
        )

    def get_capabilities(self) -> ProviderCapabilityInfo:
        return ProviderCapabilityInfo(
            provider_id=self.provider_id,
            display_name=self.display_name,
            is_available=self.is_available(),
            supported_tasks=["transcribe", "translate"],
            supported_audio_formats=["audio/wav", "audio/mp3", "audio/ogg", "audio/flac", "audio/linear16"],
            supported_languages=["125-languages"],
            features={
                "streaming_recognition": True,
                "chirp_2_foundation_model": True,
                "speaker_diarization": True,
            },
        )

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "planned",
            "provider": self.provider_id,
            "model": self.default_model,
            "is_available": self.is_available(),
            "message": "Google Cloud Speech provider is registered for enterprise Google Cloud credentials",
        }
