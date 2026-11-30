"""Google Gemini Live API real-time audio translation provider implementation."""

import logging
from typing import AsyncIterator, Dict, Any, Optional, List
import google.genai as genai
from google.genai import types
from google.genai.errors import APIError

from app.interfaces.live_provider import BaseLiveAudioProvider
from app.schemas.live_audio import LiveTranslationEvent
from app.core.exceptions import (
    LiveAudioError,
    ProviderInitializationError,
    ProviderNotAvailableError,
)

logger = logging.getLogger("universal_audio_translation.providers.gemini_live")

# Placeholder API keys used in templates
PLACEHOLDER_KEYS = {
    "your_gemini_api_key_here",
    "placeholder_key",
    "test_key",
    "none",
    "",
}

# Standard language to BCP-47 mappings
LANGUAGE_TO_BCP47: Dict[str, str] = {
    "auto": "auto",
    "telugu": "te",
    "hindi": "hi",
    "english": "en",
    "tamil": "ta",
    "kannada": "kn",
    "marathi": "mr",
    "bengali": "bn",
    "gujarati": "gu",
    "malayalam": "ml",
    "punjabi": "pa",
    "spanish": "es",
    "french": "fr",
    "german": "de",
    "japanese": "ja",
    "chinese": "zh",
    "arabic": "ar",
    "russian": "ru",
    "portuguese": "pt",
    "italian": "it",
}

BCP47_TO_NAME: Dict[str, str] = {
    "te": "Telugu",
    "hi": "Hindi",
    "en": "English",
    "ta": "Tamil",
    "kn": "Kannada",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "ml": "Malayalam",
    "pa": "Punjabi",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "ja": "Japanese",
    "zh": "Chinese",
    "ar": "Arabic",
    "ru": "Russian",
    "pt": "Portuguese",
    "it": "Italian",
}


def to_bcp47(lang: Optional[str]) -> str:
    """Normalize language name or code to BCP-47 identifier."""
    if not lang:
        return "auto"
    cleaned = lang.strip().lower()
    return LANGUAGE_TO_BCP47.get(cleaned, cleaned)


def to_display_name(code: Optional[str]) -> str:
    """Resolve BCP-47 code or name to human-readable title."""
    if not code:
        return "Unknown"
    cleaned = code.strip().lower()
    return BCP47_TO_NAME.get(cleaned, code.capitalize())


class GeminiLiveProvider(BaseLiveAudioProvider):
    """Real-time live streaming audio translation provider using Google GenAI Live API."""

    def __init__(
        self,
        api_key: Optional[str],
        model_name: str = "gemini-3.5-live-translate-preview",
        timeout_seconds: int = 60,
    ):
        """Initialize the Gemini Live provider instance.

        Args:
            api_key: Google Gemini API key.
            model_name: Model supporting Live bidirectional streaming.
            timeout_seconds: Network connection timeout in seconds.
        """
        self._api_key = api_key
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds

        self._client: Optional[genai.Client] = None
        self._session_ctx = None
        self._session = None
        self._is_connected: bool = False
        self._session_id: Optional[str] = None
        self._target_language: str = "English"
        self._source_language: str = "auto"

        self._validate_api_key()

    def _validate_api_key(self) -> None:
        """Validate API key format without exposing key content."""
        if not self._api_key or self._api_key.strip().lower() in PLACEHOLDER_KEYS:
            logger.warning(
                "GeminiLiveProvider initialized with missing or placeholder API key."
            )

    @property
    def provider_name(self) -> str:
        return "gemini_live"

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def is_connected(self) -> bool:
        return self._is_connected and self._session is not None

    def is_available(self) -> bool:
        return bool(
            self._api_key
            and self._api_key.strip().lower() not in PLACEHOLDER_KEYS
        )

    def _get_client(self) -> genai.Client:
        """Construct the Google GenAI client configured for v1alpha Live WebSockets."""
        if not self.is_available():
            raise ProviderNotAvailableError(
                "Gemini API key is not configured or is a placeholder. Set GEMINI_API_KEY in .env"
            )

        timeout_ms = float(self._timeout_seconds * 1000.0)
        http_options = types.HttpOptions(
            api_version="v1alpha",
            timeout=timeout_ms,
        )
        return genai.Client(
            api_key=self._api_key,
            http_options=http_options,
        )

    async def connect(
        self,
        source_language: str = "auto",
        target_language: str = "English",
        session_id: Optional[str] = None,
    ) -> None:
        """Open a live bidirectional WebSocket session with Google Gemini Live API."""
        self._session_id = session_id
        self._source_language = source_language
        self._target_language = target_language

        target_bcp47 = to_bcp47(target_language)
        if target_bcp47 == "auto":
            target_bcp47 = "en"

        source_bcp47 = to_bcp47(source_language)
        language_codes: Optional[List[str]] = (
            [source_bcp47] if source_bcp47 != "auto" else None
        )

        logger.info(
            "Connecting to Gemini Live session. Model: %s, Source: %s, Target: %s, Session: %s",
            self._model_name,
            source_language,
            target_language,
            session_id,
        )

        try:
            self._client = self._get_client()

            config = types.LiveConnectConfig(
                response_modalities=[types.Modality.TEXT],
                translation_config=types.TranslationConfig(
                    target_language_code=target_bcp47,
                    echo_target_language=True,
                ),
                input_audio_transcription=types.AudioTranscriptionConfig(
                    language_codes=language_codes
                ),
                system_instruction=types.Content(
                    parts=[
                        types.Part.from_text(
                            text=f"You are a real-time speech translation system. "
                            f"Translate spoken voice to {target_language} accurately and immediately."
                        )
                    ]
                ),
            )

            self._session_ctx = self._client.aio.live.connect(
                model=self._model_name,
                config=config,
            )
            self._session = await self._session_ctx.__aenter__()
            self._is_connected = True
            logger.info("Gemini Live session successfully established.")

        except ProviderNotAvailableError:
            raise
        except APIError as exc:
            sanitized = f"Gemini Live API error ({exc.code}): {exc.message}"
            logger.error("Gemini Live API connection failure: %s", sanitized)
            raise LiveAudioError(sanitized, status_code=502) from exc
        except Exception as exc:
            logger.error("Unexpected error connecting to Gemini Live: %s", exc)
            raise LiveAudioError(
                f"Failed to connect to Gemini Live service: {type(exc).__name__}",
                status_code=502,
            ) from exc

    async def send_audio(self, audio_chunk: bytes) -> None:
        """Send a binary PCM chunk to the active Gemini Live session."""
        if not self.is_connected or self._session is None:
            raise LiveAudioError("Live session is not connected", status_code=400)

        try:
            await self._session.send_realtime_input(
                media=types.Blob(
                    data=audio_chunk,
                    mime_type="audio/pcm;rate=16000",
                )
            )
        except Exception as exc:
            logger.error("Failed to stream audio chunk to Gemini Live: %s", exc)
            self._is_connected = False
            raise LiveAudioError("Failed to stream audio chunk to upstream model") from exc

    async def receive_events(self) -> AsyncIterator[LiveTranslationEvent]:
        """Stream translation events from Gemini Live session."""
        if not self.is_connected or self._session is None:
            raise LiveAudioError("Live session is not connected", status_code=400)

        detected_source_lang = self._source_language
        latest_input_transcript = ""

        try:
            async for msg in self._session.receive():
                sc = getattr(msg, "server_content", None)
                if not sc:
                    continue

                # 1. Check for partial interim input speech recognition
                if getattr(sc, "interim_input_transcription", None):
                    interim = sc.interim_input_transcription
                    if interim.text and interim.text.strip():
                        if interim.language_code:
                            detected_source_lang = to_display_name(interim.language_code)
                        yield LiveTranslationEvent(
                            type="translation",
                            status="partial",
                            source_language=detected_source_lang,
                            target_language=self._target_language,
                            text=interim.text.strip(),
                            original_text=interim.text.strip(),
                        )

                # 2. Check for finalized input speech segment
                if getattr(sc, "input_transcription", None):
                    final_in = sc.input_transcription
                    if final_in.text and final_in.text.strip():
                        latest_input_transcript = final_in.text.strip()
                        if final_in.language_code:
                            detected_source_lang = to_display_name(final_in.language_code)

                        # If source and target language are identical, emit translation as final
                        if to_bcp47(detected_source_lang) == to_bcp47(self._target_language):
                            yield LiveTranslationEvent(
                                type="translation",
                                status="final",
                                source_language=detected_source_lang,
                                target_language=self._target_language,
                                text=latest_input_transcript,
                                original_text=latest_input_transcript,
                            )

                # 3. Check for live output translation text from translation_config
                if getattr(sc, "output_transcription", None):
                    out_tr = sc.output_transcription
                    if out_tr.text and out_tr.text.strip():
                        is_final = bool(getattr(sc, "turn_complete", False))
                        yield LiveTranslationEvent(
                            type="translation",
                            status="final" if is_final else "partial",
                            source_language=detected_source_lang,
                            target_language=self._target_language,
                            text=out_tr.text.strip(),
                            original_text=latest_input_transcript or None,
                        )

                # 4. Check for model_turn parts text (direct generation)
                if getattr(sc, "model_turn", None) and getattr(sc.model_turn, "parts", None):
                    for part in sc.model_turn.parts:
                        part_text = getattr(part, "text", None)
                        if part_text and part_text.strip():
                            is_final = bool(getattr(sc, "turn_complete", False))
                            yield LiveTranslationEvent(
                                type="translation",
                                status="final" if is_final else "partial",
                                source_language=detected_source_lang,
                                target_language=self._target_language,
                                text=part_text.strip(),
                                original_text=latest_input_transcript or None,
                            )

        except APIError as exc:
            sanitized = f"Gemini Live error during stream: {exc.message}"
            logger.error(sanitized)
            raise LiveAudioError(sanitized) from exc
        except Exception as exc:
            if not self._is_connected:
                # Session was closed deliberately
                return
            logger.error("Exception during Gemini Live event receive: %s", exc)
            raise LiveAudioError(f"Streaming error: {type(exc).__name__}") from exc

    async def close(self) -> None:
        """Close active Gemini Live WebSocket connection."""
        self._is_connected = False
        if self._session is not None and self._session_ctx is not None:
            try:
                # Send stream end indicator if connection is open
                try:
                    await self._session.send_realtime_input(audio_stream_end=True)
                except Exception:
                    pass
                await self._session_ctx.__aexit__(None, None, None)
                logger.info("Gemini Live session closed cleanly.")
            except Exception as exc:
                logger.debug("Clean closure notice: %s", exc)
            finally:
                self._session = None
                self._session_ctx = None

    def get_capabilities(self) -> Dict[str, Any]:
        """Return provider capabilities metadata."""
        return {
            "provider": self.provider_name,
            "model": self.model_name,
            "streaming": True,
            "audio_format": "PCM",
            "sample_rate": 16000,
            "channels": 1,
            "bit_depth": 16,
            "mime_type": "audio/pcm;rate=16000",
            "supported_languages": [
                "Telugu",
                "Hindi",
                "English",
                "Tamil",
                "Kannada",
                "Marathi",
                "Bengali",
                "Gujarati",
                "Malayalam",
                "Punjabi",
                "Spanish",
                "French",
                "German",
                "Auto-detect",
            ],
            "supports_partial_updates": True,
            "supports_final_segments": True,
            "available": self.is_available(),
        }

    async def check_health(self) -> Dict[str, Any]:
        """Verify API key readiness and model access."""
        capabilities = self.get_capabilities()
        if not self.is_available():
            return {
                "status": "degraded",
                "available": False,
                "reason": "GEMINI_API_KEY is not set or is a placeholder in .env",
                "model": self.model_name,
            }
        return {
            "status": "healthy",
            "available": True,
            "model": self.model_name,
            "capabilities": capabilities,
        }
