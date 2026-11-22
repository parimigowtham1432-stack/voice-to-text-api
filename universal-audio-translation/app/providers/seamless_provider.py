"""SeamlessM4T AI Provider stub preparing for future Meta SeamlessM4T integration."""

from typing import Any, Dict, Optional
from app.core.exceptions import ProviderNotAvailableError
from app.interfaces.provider import BaseAudioProvider
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import ProviderCapabilityInfo


class SeamlessM4TProvider(BaseAudioProvider):
    """Provider architecture for Meta SeamlessM4T (Massively Multilingual & Multimodal Machine Translation).

    Prepared for end-to-end expressive speech-to-text and speech-to-speech translation.
    """

    def __init__(self, model_name: str = "seamless-m4t-v2-large", device: str = "cpu"):
        self._model_name = model_name
        self._device = device

    @property
    def provider_id(self) -> str:
        return "seamless_m4t"

    @property
    def display_name(self) -> str:
        return "Meta SeamlessM4T v2"

    @property
    def default_model(self) -> str:
        return self._model_name

    def is_available(self) -> bool:
        """Returns False until SeamlessM4T transformers pipeline and weights are configured."""
        return False

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranscriptionData:
        raise ProviderNotAvailableError(
            "SeamlessM4T provider is planned and requires huggingface transformers & model checkpoint setup."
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
            "SeamlessM4T provider is planned and requires huggingface transformers & model checkpoint setup."
        )

    def get_capabilities(self) -> ProviderCapabilityInfo:
        return ProviderCapabilityInfo(
            provider_id=self.provider_id,
            display_name=self.display_name,
            is_available=self.is_available(),
            supported_tasks=["transcribe", "translate"],
            supported_audio_formats=["audio/wav", "audio/mp3", "audio/ogg", "audio/flac"],
            supported_languages=["101-languages", "multilingual"],
            features={
                "direct_speech_to_translation": True,
                "expressive_speech_translation": True,
                "speech_to_speech_ready": True,
            },
        )

    async def check_health(self) -> Dict[str, Any]:
        return {
            "status": "planned",
            "provider": self.provider_id,
            "model": self._model_name,
            "is_available": False,
            "message": "SeamlessM4T provider is registered for future expansion",
        }
