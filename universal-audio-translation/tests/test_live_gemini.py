"""Live end-to-end integration test against the real Google Gemini API.

This test is automatically skipped unless a valid, non-placeholder
GEMINI_API_KEY is set in your .env file or environment.
"""

import os
import pytest
from app.config import get_settings
from app.providers.gemini_provider import GeminiProvider, PLACEHOLDER_KEYS
from tests.conftest import generate_dummy_wav_bytes


def has_live_gemini_key() -> bool:
    settings = get_settings()
    key = settings.GEMINI_API_KEY
    if not key or not key.strip():
        return False
    if key.strip().lower() in PLACEHOLDER_KEYS:
        return False
    return True


@pytest.mark.skipif(
    not has_live_gemini_key(),
    reason="Live Gemini API test skipped: GEMINI_API_KEY is not set or is placeholder in .env",
)
@pytest.mark.asyncio
async def test_live_gemini_audio_transcription():
    """Verify live Gemini audio transcription against Google's actual API."""
    from app.core.exceptions import AudioProcessingError

    settings = get_settings()
    provider = GeminiProvider(
        api_key=settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_MODEL,
        timeout_seconds=settings.GEMINI_TIMEOUT_SECONDS,
    )
    assert provider.is_available() is True

    # 1.0s clean PCM WAV audio tone
    sample_wav = generate_dummy_wav_bytes(duration_seconds=1.0)

    try:
        result = await provider.transcribe(
            audio_bytes=sample_wav,
            mime_type="audio/wav",
            language="English",
        )
        assert result is not None
        assert isinstance(result.text, str)
        assert result.confidence is not None
    except AudioProcessingError as e:
        if "503" in str(e) or "high demand" in str(e).lower():
            pytest.skip(f"Google Gemini server temporarily busy (503): {e}")
        raise


@pytest.mark.skipif(
    not has_live_gemini_key(),
    reason="Live Gemini API test skipped: GEMINI_API_KEY is not set or is placeholder in .env",
)
@pytest.mark.asyncio
async def test_live_gemini_audio_translation():
    """Verify live Gemini audio translation against Google's actual API."""
    from app.core.exceptions import AudioProcessingError

    settings = get_settings()
    provider = GeminiProvider(
        api_key=settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_MODEL,
        timeout_seconds=settings.GEMINI_TIMEOUT_SECONDS,
    )
    assert provider.is_available() is True

    sample_wav = generate_dummy_wav_bytes(duration_seconds=1.0)

    try:
        result = await provider.translate(
            audio_bytes=sample_wav,
            mime_type="audio/wav",
            target_language="English",
        )
        assert result is not None
        assert isinstance(result.translated_text, str)
        assert result.target_language == "English"
    except AudioProcessingError as e:
        if "503" in str(e) or "high demand" in str(e).lower():
            pytest.skip(f"Google Gemini server temporarily busy (503): {e}")
        raise
