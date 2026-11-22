"""Google Gemini AI Audio Provider using official google-genai SDK."""

import asyncio
import json
import logging
import re
import socket
import ssl
import time
from typing import Any, Dict, Optional
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

from app.core.exceptions import (
    AudioProcessingError,
    InvalidAudioError,
    ProviderNotAvailableError,
)
from app.interfaces.provider import BaseAudioProvider
from app.schemas.audio import TranscriptionData, TranslationData
from app.schemas.capabilities import ProviderCapabilityInfo

logger = logging.getLogger(__name__)

PLACEHOLDER_KEYS = {
    "your_gemini_api_key_here",
    "your_api_key_here",
    "placeholder",
    "none",
    "test_key",
}

API_HOST = "generativelanguage.googleapis.com"
API_PORT = 443


class GeminiTranscriptionResponse(BaseModel):
    """Structured response schema for verbatim audio transcription."""

    text: str = Field(
        ...,
        description="Verbatim transcription of the speech in original spoken language without omission.",
    )
    detected_language: str = Field(
        ...,
        description="Name or ISO code of the detected spoken language (e.g. 'English', 'Telugu', 'Hindi').",
    )


class GeminiTranslationResponse(BaseModel):
    """Structured response schema for cross-lingual audio translation."""

    translated_text: str = Field(
        ...,
        description="Accurate and fluent translation of the speech into the requested target language.",
    )
    source_language: str = Field(
        ...,
        description="Name or ISO code of the detected or provided source language.",
    )
    original_text: Optional[str] = Field(
        default=None,
        description="Verbatim transcription of the original speech if discernible.",
    )


def _mask_key(key: Optional[str]) -> str:
    """Mask API key for safe diagnostic logging."""
    if not key:
        return "None"
    key_str = key.strip()
    if len(key_str) <= 8:
        return "***"
    return f"{key_str[:4]}...{key_str[-4:]}"


def _sanitize_error(error_msg: str) -> str:
    """Remove potential API keys or sensitive tokens from error strings."""
    return re.sub(
        r"(?:key|api_key|token)[=:][\w-]+",
        "key=***masked***",
        error_msg,
        flags=re.IGNORECASE,
    )


def diagnose_network_transport(host: str = API_HOST, port: int = API_PORT, timeout_sec: float = 5.0) -> Dict[str, Any]:
    """Perform diagnostic check on DNS resolution and TLS handshake."""
    diag: Dict[str, Any] = {
        "host": host,
        "port": port,
        "dns_resolved": False,
        "resolved_ips": [],
        "tcp_connected": False,
        "tls_handshake": False,
        "tls_version": None,
        "cipher": None,
        "handshake_latency_ms": None,
        "error": None,
    }
    t0 = time.perf_counter()
    try:
        addr_info = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        ips = [ai[4][0] for ai in addr_info if ai[4]]
        diag["dns_resolved"] = True
        diag["resolved_ips"] = ips[:4]

        # Test TCP connection and SSL wrap on first resolved address
        target_ip = ips[0]
        sock = socket.socket(socket.AF_INET if ":" not in target_ip else socket.AF_INET6, socket.SOCK_STREAM)
        sock.settimeout(timeout_sec)
        sock.connect((target_ip, port))
        diag["tcp_connected"] = True

        ctx = ssl.create_default_context()
        ss = ctx.wrap_socket(sock, server_hostname=host)
        diag["tls_handshake"] = True
        diag["tls_version"] = ss.version()
        cipher_info = ss.cipher()
        diag["cipher"] = cipher_info[0] if cipher_info else None
        diag["handshake_latency_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        ss.close()
    except Exception as e:
        diag["error"] = _sanitize_error(f"{type(e).__name__}: {str(e)}")
        logger.warning("Diagnostic network check error: %s", diag["error"])

    return diag


class GeminiProvider(BaseAudioProvider):
    """Production Google Gemini Audio Provider using the official google-genai SDK.

    Directly leverages Gemini multimodal audio understanding for verbatim
    speech transcription and direct cross-lingual speech-to-text translation.
    """

    SUPPORTED_MIME_TYPES = [
        "audio/wav",
        "audio/mp3",
        "audio/mpeg",
        "audio/ogg",
        "audio/flac",
        "audio/m4a",
        "audio/mp4",
        "audio/webm",
        "audio/aac",
        "audio/x-wav",
        "audio/wave",
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-3.1-flash-lite",
        timeout_seconds: int = 60,
    ):
        self._api_key = api_key.strip() if api_key else None
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._client: Optional[genai.Client] = None

        if self.is_available():
            # CRITICAL FIX: google-genai SDK's types.HttpOptions expects timeout in MILLISECONDS.
            # Passing timeout in seconds (e.g. 60) results in 60 / 1000.0 = 0.06s (60ms) socket timeout,
            # which causes "_ssl.c:989: The handshake operation timed out" during TLS negotiation.
            timeout_ms = float(self._timeout_seconds * 1000.0)
            http_options = types.HttpOptions(timeout=timeout_ms)
            self._client = genai.Client(api_key=self._api_key, http_options=http_options)

            logger.info(
                "GeminiProvider initialized: model=%s, key=%s, timeout=%ds (%dms)",
                self._model_name,
                _mask_key(self._api_key),
                self._timeout_seconds,
                int(timeout_ms),
            )
        else:
            logger.warning(
                "GeminiProvider initialized without active API key (model=%s)",
                self._model_name,
            )

    @property
    def provider_id(self) -> str:
        return "gemini"

    @property
    def display_name(self) -> str:
        return "Google Gemini Multimodal Audio"

    @property
    def default_model(self) -> str:
        return self._model_name

    def is_available(self) -> bool:
        """Available only if an actual non-placeholder API key is configured."""
        if not self._api_key:
            return False
        if self._api_key.lower() in PLACEHOLDER_KEYS:
            return False
        return True

    def _ensure_client(self) -> genai.Client:
        """Validate client and return active genai.Client instance."""
        if not self.is_available() or self._client is None:
            raise ProviderNotAvailableError(
                "Google Gemini API key is not configured or is a placeholder. "
                "Please set a valid GEMINI_API_KEY in your .env file or environment."
            )
        return self._client

    def _normalize_mime_type(self, mime_type: str) -> str:
        """Normalize MIME type to Gemini API accepted standard."""
        mime = mime_type.lower().strip()
        if mime in ("audio/x-wav", "audio/wave"):
            return "audio/wav"
        if mime == "audio/mp3":
            return "audio/mpeg"
        if mime == "audio/m4a":
            return "audio/mp4"
        return mime

    async def transcribe(
        self,
        audio_bytes: bytes,
        mime_type: str,
        language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranscriptionData:
        """Transcribe speech verbatim using Gemini multimodal audio capabilities."""
        client = self._ensure_client()

        if not audio_bytes or len(audio_bytes) == 0:
            raise InvalidAudioError("Uploaded audio buffer is empty.")

        normalized_mime = self._normalize_mime_type(mime_type)
        start_time = time.perf_counter()

        logger.info(
            "Transcribing audio with Gemini: size=%d bytes, mime=%s, expected_lang=%s, model=%s",
            len(audio_bytes),
            normalized_mime,
            language or "auto-detect",
            self._model_name,
        )

        lang_instruction = (
            f"The spoken language is expected to be {language}."
            if language
            else "Automatically detect the spoken language."
        )

        prompt = (
            "You are an expert, highly accurate audio transcription system.\n"
            "Listen to the attached audio and transcribe all spoken words verbatim in their original spoken language.\n"
            f"{lang_instruction}\n"
            "Provide the verbatim text and identify the detected language accurately. If audio contains only non-speech tones or silence, return a brief descriptive notation."
        )

        def _call_gemini() -> str:
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=normalized_mime)
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiTranscriptionResponse,
            )
            response = client.models.generate_content(
                model=self._model_name,
                contents=[audio_part, prompt],
                config=config,
            )
            return response.text or ""

        try:
            raw_response = await asyncio.wait_for(
                asyncio.to_thread(_call_gemini),
                timeout=float(self._timeout_seconds + 5),
            )
            cleaned = raw_response.strip()

            # Strip markdown block if model output includes code block wrapper
            if cleaned.startswith("```"):
                lines = cleaned.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                cleaned = "\n".join(lines).strip()

            try:
                parsed_data = json.loads(cleaned)
                text = parsed_data.get("text", "")
                detected_lang = parsed_data.get("detected_language", language)
            except Exception:
                text = cleaned
                detected_lang = language

            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.info(
                "Gemini transcription successful in %.2f ms (detected_lang=%s, chars=%d)",
                elapsed_ms,
                detected_lang,
                len(text),
            )

            return TranscriptionData(
                text=text,
                detected_language=detected_lang,
                confidence=1.0 if text else 0.0,
            )

        except ProviderNotAvailableError:
            raise
        except (asyncio.TimeoutError, TimeoutError) as e:
            logger.error("Gemini audio transcription timed out after %ds", self._timeout_seconds)
            raise AudioProcessingError(
                f"Gemini API transcription request timed out after {self._timeout_seconds} seconds."
            )
        except errors.APIError as e:
            sanitized = _sanitize_error(str(e))
            logger.error("Gemini APIError during transcription: %s", sanitized)
            raise AudioProcessingError(f"Gemini API error: {sanitized}")
        except Exception as e:
            sanitized = _sanitize_error(str(e))
            logger.error("Gemini transcription failed: %s", sanitized, exc_info=True)
            raise AudioProcessingError(f"Gemini transcription failed: {sanitized}")

    async def translate(
        self,
        audio_bytes: bytes,
        mime_type: str,
        target_language: str,
        source_language: Optional[str] = None,
        **kwargs: Any,
    ) -> TranslationData:
        """Translate speech in audio directly into target language with Gemini."""
        client = self._ensure_client()

        if not audio_bytes or len(audio_bytes) == 0:
            raise InvalidAudioError("Uploaded audio buffer is empty.")

        normalized_mime = self._normalize_mime_type(mime_type)
        start_time = time.perf_counter()

        logger.info(
            "Translating audio with Gemini: size=%d bytes, mime=%s, target_lang=%s, source_lang=%s, model=%s",
            len(audio_bytes),
            normalized_mime,
            target_language,
            source_language or "auto-detect",
            self._model_name,
        )

        lang_instruction = (
            f"The spoken language in the audio is {source_language}."
            if source_language
            else "Automatically detect the spoken source language (e.g. Telugu, Hindi, Spanish, etc.)."
        )

        prompt = (
            f"You are an expert audio translation system.\n"
            f"Translate the speech in the provided audio accurately, fluently, and idiomatically into {target_language}.\n"
            f"{lang_instruction}\n"
            "Also provide the verbatim transcription in the original spoken language if discernible. If audio contains only non-speech tones or silence, state [silence] or [tone]."
        )

        def _call_gemini() -> str:
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=normalized_mime)
            config = types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=GeminiTranslationResponse,
            )
            response = client.models.generate_content(
                model=self._model_name,
                contents=[audio_part, prompt],
                config=config,
            )
            return response.text or ""

        try:
            raw_response = await asyncio.wait_for(
                asyncio.to_thread(_call_gemini),
                timeout=float(self._timeout_seconds + 5),
            )
            cleaned = raw_response.strip()

            if cleaned.startswith("```"):
                lines = cleaned.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                cleaned = "\n".join(lines).strip()

            try:
                parsed = json.loads(cleaned)
                translated_text = parsed.get("translated_text", "")
                detected_source = parsed.get("source_language", source_language)
                original_text = parsed.get("original_text")
            except Exception:
                translated_text = cleaned
                detected_source = source_language
                original_text = None

            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.info(
                "Gemini translation successful in %.2f ms (source_lang=%s -> target_lang=%s, chars=%d)",
                elapsed_ms,
                detected_source,
                target_language,
                len(translated_text),
            )

            return TranslationData(
                translated_text=translated_text,
                target_language=target_language,
                source_language=detected_source,
                original_text=original_text,
                confidence=1.0 if translated_text else 0.0,
            )

        except ProviderNotAvailableError:
            raise
        except (asyncio.TimeoutError, TimeoutError) as e:
            logger.error("Gemini audio translation timed out after %ds", self._timeout_seconds)
            raise AudioProcessingError(
                f"Gemini API translation request timed out after {self._timeout_seconds} seconds."
            )
        except errors.APIError as e:
            sanitized = _sanitize_error(str(e))
            logger.error("Gemini APIError during translation: %s", sanitized)
            raise AudioProcessingError(f"Gemini API error: {sanitized}")
        except Exception as e:
            sanitized = _sanitize_error(str(e))
            logger.error("Gemini translation failed: %s", sanitized, exc_info=True)
            raise AudioProcessingError(f"Gemini translation failed: {sanitized}")

    def get_capabilities(self) -> ProviderCapabilityInfo:
        return ProviderCapabilityInfo(
            provider_id=self.provider_id,
            display_name=self.display_name,
            is_available=self.is_available(),
            supported_tasks=["transcribe", "translate"],
            supported_audio_formats=self.SUPPORTED_MIME_TYPES,
            supported_languages=[
                "universal",
                "en", "es", "fr", "de", "hi", "te", "ta", "kn", "ml", "mr",
                "gu", "bn", "pa", "ur", "zh", "ja", "ar", "pt", "ru"
            ],
            features={
                "direct_speech_to_translation": True,
                "language_auto_detection": True,
                "multimodal_reasoning": True,
                "word_level_timestamps": False,
                "streaming": False,
            },
        )

    async def check_health(self) -> Dict[str, Any]:
        available = self.is_available()
        network_diag = diagnose_network_transport()
        is_healthy = available and network_diag.get("tls_handshake", False)
        return {
            "status": "healthy" if is_healthy else ("degraded" if available else "unconfigured"),
            "provider": self.provider_id,
            "model": self._model_name,
            "api_key_configured": available,
            "network_transport": network_diag,
            "message": (
                "Gemini ready for audio translation"
                if is_healthy
                else ("Network/TLS handshake issue" if available else "GEMINI_API_KEY is not set or is a placeholder")
            ),
        }
