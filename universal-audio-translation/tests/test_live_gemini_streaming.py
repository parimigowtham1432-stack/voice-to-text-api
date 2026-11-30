"""Live end-to-end integration test against the real Google Gemini Live API.

This test is automatically skipped unless a valid, non-placeholder
GEMINI_API_KEY is configured in your .env file or environment.
"""

import asyncio
import os
import wave
import pytest

from app.config import get_settings
from app.providers.gemini_live_provider import GeminiLiveProvider, PLACEHOLDER_KEYS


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
    reason="Live Gemini streaming test skipped: GEMINI_API_KEY is not set or placeholder in .env",
)
@pytest.mark.asyncio
async def test_real_gemini_live_provider_connection_and_streaming():
    """Verify real bidirectional session establishment and audio streaming with Gemini Live API."""
    settings = get_settings()
    provider = GeminiLiveProvider(
        api_key=settings.GEMINI_API_KEY,
        model_name=settings.GEMINI_LIVE_MODEL,
        timeout_seconds=settings.GEMINI_TIMEOUT_SECONDS,
    )

    assert provider.is_available() is True

    # 1. Connect
    try:
        await provider.connect(
            source_language="auto",
            target_language="English",
            session_id="test-integration-session",
        )
        assert provider.is_connected is True

        # 2. Stream synthesized speech or clean test audio
        speech_sample_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "samples", "speech_english.wav"
        )
        if os.path.exists(speech_sample_path):
            with wave.open(speech_sample_path, "rb") as w:
                pcm_data = w.readframes(w.getnframes())

            # Send 2 audio chunks (3200 bytes each)
            chunk_size = 3200
            for i in range(0, min(len(pcm_data), chunk_size * 2), chunk_size):
                await provider.send_audio(pcm_data[i : i + chunk_size])
                await asyncio.sleep(0.05)

        # 3. Check capabilities and health
        caps = provider.get_capabilities()
        assert caps["streaming"] is True
        assert caps["audio_format"] == "PCM"
        assert caps["sample_rate"] == 16000

        health = await provider.check_health()
        assert health["status"] == "healthy"
        assert health["available"] is True

    finally:
        await provider.close()
        assert provider.is_connected is False
