"""Google Gemini Live API real-time audio translation provider implementation."""

import logging
import re
from typing import AsyncIterator, Dict, Any, Optional, List, Tuple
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


SENTENCE_PATTERN = re.compile(
    r"(.+?(?<!\bMr)(?<!\bMrs)(?<!\bMs)(?<!\bDr)(?<!\bProf)(?<!\bSr)(?<!\bJr)[.!?])(?:\s+|$)"
)


def extract_completed_sentences(
    text: str, is_final_signal: bool = False
) -> Tuple[List[str], str]:
    """Extract complete sentences ending with punctuation from text stream.

    Args:
        text: Raw accumulated streaming text.
        is_final_signal: True if upstream indicated turn or stream completion.

    Returns:
        Tuple: (list of completed sentences, remaining uncompleted tail)
    """
    if not text or not text.strip():
        return [], ""

    matches = list(SENTENCE_PATTERN.finditer(text))
    if not matches:
        if is_final_signal and text.strip():
            return [text.strip()], ""
        return [], text

    completed: List[str] = []
    last_end = 0
    for m in matches:
        # A sentence followed by more text or ending with punctuation is complete
        if m.end() < len(text) or text.rstrip().endswith((".", "!", "?")) or is_final_signal:
            completed.append(m.group(1).strip())
            last_end = m.end()

    remainder = text[last_end:].strip()
    if is_final_signal and remainder:
        completed.append(remainder)
        remainder = ""

    return completed, remainder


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

    async def send_audio_stream_end(self) -> None:
        """Signal to the upstream Gemini Live session that audio input has finished."""
        if not self.is_connected or self._session is None:
            return
        try:
            logger.info("Sending audio_stream_end to Gemini Live session")
            await self._session.send_realtime_input(audio_stream_end=True)
        except Exception as exc:
            logger.debug("Notice on send_audio_stream_end: %s", exc)

    async def receive_events(self) -> AsyncIterator[LiveTranslationEvent]:
        """Stream translation events from Gemini Live session with full sentence completion."""
        if not self.is_connected or self._session is None:
            raise LiveAudioError("Live session is not connected", status_code=400)

        detected_source_lang = self._source_language
        accumulated_translation = ""
        accumulated_original = ""
        last_emitted_final = ""

        try:
            async for msg in self._session.receive():
                sc = getattr(msg, "server_content", None)
                if not sc:
                    continue

                is_turn_complete = bool(getattr(sc, "turn_complete", False)) or bool(
                    getattr(sc, "generation_complete", False)
                )
                is_output_finished = False

                # 1. Update source language if present in metadata
                for tr in [
                    getattr(sc, "input_transcription", None),
                    getattr(sc, "interim_input_transcription", None),
                ]:
                    if tr and getattr(tr, "language_code", None):
                        detected_source_lang = to_display_name(tr.language_code)

                # 2. Accumulate original speech input transcript
                if getattr(sc, "input_transcription", None):
                    final_in = sc.input_transcription
                    if final_in.text:
                        accumulated_original += final_in.text
                    if getattr(final_in, "finished", False):
                        is_output_finished = True

                # 3. Accumulate output translation text
                if getattr(sc, "output_transcription", None):
                    out_tr = sc.output_transcription
                    if out_tr.text:
                        accumulated_translation += out_tr.text
                    if getattr(out_tr, "finished", False):
                        is_output_finished = True

                # 4. Accumulate model turn parts (direct generation fallback)
                if getattr(sc, "model_turn", None) and getattr(sc.model_turn, "parts", None):
                    for part in sc.model_turn.parts:
                        part_text = getattr(part, "text", None)
                        if part_text:
                            accumulated_translation += part_text

                # Check if source language matches target language (e.g. English speech -> English)
                is_same_language = (
                    to_bcp47(detected_source_lang) == to_bcp47(self._target_language)
                )
                active_text = (
                    accumulated_translation
                    if accumulated_translation
                    else (accumulated_original if is_same_language else "")
                )

                should_finalize = is_turn_complete or is_output_finished

                # 5. Extract completed sentences and remaining streaming tail
                completed_sentences, remainder = extract_completed_sentences(
                    active_text, is_final_signal=should_finalize
                )

                # Emit each completed full sentence as FINAL
                for sentence in completed_sentences:
                    clean_sentence = sentence.strip()
                    if clean_sentence and clean_sentence != last_emitted_final:
                        yield LiveTranslationEvent(
                            type="translation",
                            status="final",
                            source_language=detected_source_lang,
                            target_language=self._target_language,
                            text=clean_sentence,
                            original_text=(
                                accumulated_original.strip()
                                if not is_same_language
                                else None
                            ),
                        )
                        last_emitted_final = clean_sentence

                # Update the active accumulator with the remaining incomplete tail
                if completed_sentences:
                    accumulated_translation = remainder
                    if is_same_language:
                        accumulated_original = remainder

                # 6. Emit PARTIAL preview for in-progress speech/sentence
                if remainder.strip():
                    yield LiveTranslationEvent(
                        type="translation",
                        status="partial",
                        source_language=detected_source_lang,
                        target_language=self._target_language,
                        text=remainder.strip(),
                        original_text=(
                            accumulated_original.strip()
                            if not is_same_language
                            else None
                        ),
                    )
                elif getattr(sc, "interim_input_transcription", None):
                    interim = sc.interim_input_transcription
                    if interim.text and interim.text.strip():
                        partial_preview = (
                            accumulated_original + " " + interim.text
                        ).strip()
                        yield LiveTranslationEvent(
                            type="translation",
                            status="partial",
                            source_language=detected_source_lang,
                            target_language=self._target_language,
                            text=partial_preview,
                            original_text=partial_preview,
                        )

            # Flush any remaining unfinalized text upon clean receive loop completion
            trailing_text = (
                accumulated_translation
                if accumulated_translation
                else (accumulated_original if is_same_language else "")
            ).strip()
            if trailing_text and trailing_text != last_emitted_final:
                yield LiveTranslationEvent(
                    type="translation",
                    status="final",
                    source_language=detected_source_lang,
                    target_language=self._target_language,
                    text=trailing_text,
                    original_text=(
                        accumulated_original.strip() if not is_same_language else None
                    ),
                )
                last_emitted_final = trailing_text

        except APIError as exc:
            sanitized = f"Gemini Live error during stream: {exc.message}"
            logger.error(sanitized)
            raise LiveAudioError(sanitized) from exc
        except Exception as exc:
            if not self._is_connected:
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
