"""Centralized ModelManager orchestrating all AI providers and model lifecycles."""

import logging
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from app.config import Settings, get_settings
from app.core.exceptions import ProviderNotAvailableError
from app.interfaces.provider import BaseAudioProvider
from app.providers.gemini_provider import GeminiProvider
from app.providers.google_speech_provider import GoogleSpeechProvider
from app.providers.seamless_provider import SeamlessM4TProvider
from app.providers.whisper_provider import WhisperProvider
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import CapabilitiesData
from app.schemas.models import ActiveModelData, ModelInfo, ModelsListData

logger = logging.getLogger(__name__)


class ModelManager:
    """Central manager decoupling API endpoints from concrete AI providers.

    Manages registration, capability aggregation, active provider routing,
    and fallback handling across Gemini, Whisper, SeamlessM4T, and Google Speech.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self._providers: Dict[str, BaseAudioProvider] = {}
        self._active_provider_id: str = settings.DEFAULT_AUDIO_PROVIDER

        self._initialize_providers()

    def _initialize_providers(self) -> None:
        """Register all built-in and extensible AI providers."""
        # 1. Primary AI Provider: Google Gemini
        gemini = GeminiProvider(
            api_key=self.settings.GEMINI_API_KEY,
            model_name=self.settings.GEMINI_MODEL,
            timeout_seconds=self.settings.GEMINI_TIMEOUT_SECONDS,
        )
        self.register_provider(gemini)

        # 2. Future Provider: OpenAI Whisper
        whisper = WhisperProvider(
            model_size=self.settings.WHISPER_MODEL_SIZE,
            device=self.settings.WHISPER_DEVICE,
        )
        self.register_provider(whisper)

        # 3. Future Provider: Meta SeamlessM4T
        seamless = SeamlessM4TProvider(
            model_name=self.settings.SEAMLESS_MODEL_NAME,
            device=self.settings.SEAMLESS_DEVICE,
        )
        self.register_provider(seamless)

        # 4. Future Provider: Google Cloud Speech
        google_speech = GoogleSpeechProvider(
            credentials_path=self.settings.GOOGLE_APPLICATION_CREDENTIALS_PATH,
        )
        self.register_provider(google_speech)

        logger.info(
            "ModelManager initialized with active provider: %s (registered: %s)",
            self._active_provider_id,
            list(self._providers.keys()),
        )

    def register_provider(self, provider: BaseAudioProvider) -> None:
        """Register a provider implementing BaseAudioProvider."""
        self._providers[provider.provider_id] = provider

    def get_provider(self, provider_id: Optional[str] = None) -> BaseAudioProvider:
        """Retrieve a provider by ID or return the active default provider."""
        target_id = provider_id or self._active_provider_id
        provider = self._providers.get(target_id)
        if not provider:
            raise ProviderNotAvailableError(
                f"Requested provider '{target_id}' is not registered. "
                f"Available registered providers: {list(self._providers.keys())}"
            )
        return provider

    @property
    def active_provider(self) -> BaseAudioProvider:
        """Return currently active default provider."""
        return self.get_provider(self._active_provider_id)

    def set_active_provider(self, provider_id: str) -> None:
        """Change the active default provider at runtime."""
        if provider_id not in self._providers:
            raise ProviderNotAvailableError(
                f"Cannot set active provider to '{provider_id}'. Not in registered providers."
            )
        self._active_provider_id = provider_id

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        provider_id: Optional[str] = None,
        **kwargs: Any,
    ) -> Tuple[TranscriptionData, str, str]:
        """Perform transcription through selected or default provider.

        Returns:
            Tuple of (TranscriptionData, provider_id, model_name)
        """
        provider = self.get_provider(provider_id)
        result = await provider.transcribe(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
            **kwargs,
        )
        return result, provider.provider_id, provider.default_model

    async def translate(
        self,
        audio_bytes: bytes,
        mime_type: str,
        target_language: str,
        source_language: Optional[str] = None,
        provider_id: Optional[str] = None,
        **kwargs: Any,
    ) -> Tuple[TranslationData, str, str]:
        """Perform direct translation through selected or default provider.

        Returns:
            Tuple of (TranslationData, provider_id, model_name)
        """
        provider = self.get_provider(provider_id)
        result = await provider.translate(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            target_language=target_language,
            source_language=source_language,
            **kwargs,
        )
        return result, provider.provider_id, provider.default_model

    def list_models(self) -> ModelsListData:
        """Enumerate all registered models and their operational status."""
        models: List[ModelInfo] = []

        descriptions = {
            "gemini": "Google Gemini multimodal audio model supporting transcription and cross-lingual translation.",
            "whisper": "OpenAI Whisper end-to-end speech recognition and translation model.",
            "seamless_m4t": "Meta SeamlessM4T v2 expressive multimodal translation model.",
            "google_speech": "Google Cloud Speech-to-Text foundation model Chirp 2.",
        }

        for pid, provider in self._providers.items():
            is_active = pid == self._active_provider_id
            is_avail = provider.is_available()

            if is_active and is_avail:
                status = "active"
            elif is_avail:
                status = "ready"
            elif pid in ("whisper", "seamless_m4t", "google_speech"):
                status = "planned"
            else:
                status = "unconfigured"

            caps = provider.get_capabilities()
            models.append(
                ModelInfo(
                    id=f"{pid}/{provider.default_model}",
                    name=provider.display_name,
                    provider=pid,
                    status=status,
                    description=descriptions.get(pid, "Audio translation and transcription provider"),
                    supported_tasks=caps.supported_tasks,
                    is_default=is_active,
                )
            )

        return ModelsListData(
            total=len(models),
            active_model_id=f"{self._active_provider_id}/{self.active_provider.default_model}",
            models=models,
        )

    def get_active_model_info(self) -> ActiveModelData:
        """Get details and configuration of the active model."""
        provider = self.active_provider
        is_avail = provider.is_available()

        status = "active" if is_avail else "unconfigured"
        caps = provider.get_capabilities()

        params: Dict[str, Any] = {
            "model_name": provider.default_model,
            "max_audio_size_bytes": self.settings.MAX_AUDIO_SIZE_BYTES,
        }

        if provider.provider_id == "gemini":
            params["api_configured"] = provider.is_available()

        return ActiveModelData(
            id=f"{provider.provider_id}/{provider.default_model}",
            name=provider.display_name,
            provider=provider.provider_id,
            status=status,
            supported_tasks=caps.supported_tasks,
            parameters=params,
        )

    def get_capabilities(self) -> CapabilitiesData:
        """Aggregate capabilities across all providers."""
        available_ids = [pid for pid, p in self._providers.items() if p.is_available()]
        all_caps = {pid: p.get_capabilities() for pid, p in self._providers.items()}

        return CapabilitiesData(
            active_provider=self._active_provider_id,
            available_providers=available_ids,
            all_registered_providers=list(self._providers.keys()),
            active_capabilities=self.active_provider.get_capabilities(),
            providers=all_caps,
        )

    async def check_health(self) -> Dict[str, Any]:
        """Aggregate health across system and active provider."""
        provider = self.active_provider
        prov_health = await provider.check_health()

        return {
            "status": "healthy" if provider.is_available() else "degraded",
            "active_provider": self._active_provider_id,
            "active_model": provider.default_model,
            "active_provider_health": prov_health,
            "registered_providers_count": len(self._providers),
        }


@lru_cache()
def get_model_manager() -> ModelManager:
    """Return singleton ModelManager instance."""
    settings = get_settings()
    return ModelManager(settings=settings)
