"""Comprehensive unit and integration tests for audio translation and transcription."""

import io
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import AudioProcessingError, ProviderNotAvailableError
from app.providers.gemini_provider import GeminiProvider
from app.schemas.audio import TranscriptionData, TranslationData


def test_transcribe_empty_file_returns_error(client: TestClient):
    """Empty audio uploads must immediately return 400 Bad Request."""
    files = {"file": ("empty.wav", b"", "audio/wav")}
    response = client.post("/api/v1/audio/transcribe", files=files)
    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "empty" in payload["error"].lower()


def test_translate_empty_file_returns_error(client: TestClient):
    """Empty audio uploads on translation endpoint must return 400 Bad Request."""
    files = {"file": ("empty.wav", b"", "audio/wav")}
    data = {"target_language": "English"}
    response = client.post("/api/v1/audio/translate", files=files, data=data)
    assert response.status_code == 400
    payload = response.json()
    assert payload["success"] is False
    assert "empty" in payload["error"].lower()


def test_translate_missing_target_language(client: TestClient, dummy_wav: bytes):
    """Missing required target_language parameter returns 422 Unprocessable Content."""
    files = {"file": ("speech.wav", dummy_wav, "audio/wav")}
    response = client.post("/api/v1/audio/translate", files=files)
    assert response.status_code == 422
    payload = response.json()
    assert payload["success"] is False
    assert "Validation Error" in payload["error"]


def test_unsupported_media_type(client: TestClient):
    """Uploading a non-audio file like .txt returns 415 Unsupported Media Type."""
    files = {"file": ("document.txt", b"plain text document", "text/plain")}
    response = client.post(
        "/api/v1/audio/translate",
        files=files,
        data={"target_language": "English"},
    )
    assert response.status_code == 415
    payload = response.json()
    assert payload["success"] is False
    assert "unsupported" in payload["error"].lower()


def test_transcribe_with_mocked_provider(client: TestClient, dummy_wav: bytes):
    """Endpoint integration test for English verbatim audio transcription."""
    mock_transcription = TranscriptionData(
        text="Welcome to the universal audio translation platform.",
        detected_language="English",
        confidence=1.0,
    )

    with patch(
        "app.providers.gemini_provider.GeminiProvider.transcribe",
        new_callable=AsyncMock,
        return_value=mock_transcription,
    ):
        files = {"file": ("english_speech.wav", dummy_wav, "audio/wav")}
        response = client.post("/api/v1/audio/transcribe", files=files)

        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        assert payload["data"]["text"] == "Welcome to the universal audio translation platform."
        assert payload["data"]["detected_language"] == "English"
        assert payload["metadata"]["provider"] == "gemini"
        assert payload["metadata"]["processing_time_ms"] > 0


def test_translate_telugu_to_english_endpoint(client: TestClient, dummy_wav: bytes):
    """Endpoint integration test for Telugu-to-English translation with language detection."""
    mock_translation = TranslationData(
        translated_text="Tomorrow there will be beneficial rainfall for the crops.",
        target_language="English",
        source_language="Telugu",
        original_text="రేపు పంటలకు ఉపయోగకరమైన వర్షం కురుస్తుంది.",
        confidence=1.0,
    )

    with patch(
        "app.providers.gemini_provider.GeminiProvider.translate",
        new_callable=AsyncMock,
        return_value=mock_translation,
    ):
        files = {"file": ("telugu_audio.wav", dummy_wav, "audio/wav")}
        data = {"target_language": "English", "source_language": "Telugu"}
        response = client.post("/api/v1/audio/translate", files=files, data=data)

        assert response.status_code == 200
        payload = response.json()
        assert payload["success"] is True
        assert payload["data"]["translated_text"] == "Tomorrow there will be beneficial rainfall for the crops."
        assert payload["data"]["target_language"] == "English"
        assert payload["data"]["source_language"] == "Telugu"
        assert payload["data"]["original_text"] == "రేపు పంటలకు ఉపయోగకరమైన వర్షం కురుస్తుంది."
        assert payload["metadata"]["provider"] == "gemini"


def test_transcribe_gemini_api_timeout(client: TestClient, dummy_wav: bytes):
    """API timeout triggers an AudioProcessingError and returns 502 with standard envelope."""
    with patch(
        "app.providers.gemini_provider.GeminiProvider.transcribe",
        new_callable=AsyncMock,
        side_effect=AudioProcessingError("Gemini API transcription request timed out after 60 seconds."),
    ):
        files = {"file": ("speech.wav", dummy_wav, "audio/wav")}
        response = client.post("/api/v1/audio/transcribe", files=files)

        assert response.status_code == 502
        payload = response.json()
        assert payload["success"] is False
        assert "timed out" in payload["error"].lower()


def test_translate_gemini_api_error_sanitization(client: TestClient, dummy_wav: bytes):
    """Gemini API errors must be sanitized so no raw API keys appear in the error envelope."""
    with patch(
        "app.providers.gemini_provider.GeminiProvider.translate",
        new_callable=AsyncMock,
        side_effect=AudioProcessingError("Gemini API error: 403 Forbidden [key=***masked***]"),
    ):
        files = {"file": ("speech.wav", dummy_wav, "audio/wav")}
        data = {"target_language": "English"}
        response = client.post("/api/v1/audio/translate", files=files, data=data)

        assert response.status_code == 502
        payload = response.json()
        assert payload["success"] is False
        assert "key=***masked***" in payload["error"]


def test_ssl_handshake_timeout_handling(client: TestClient, dummy_wav: bytes):
    """Verify that SSL/handshake timeout errors are caught and returned as clean 502 envelopes."""
    import ssl

    handshake_err = ssl.SSLError("_ssl.c:989: The handshake operation timed out")
    with patch(
        "app.providers.gemini_provider.GeminiProvider.transcribe",
        new_callable=AsyncMock,
        side_effect=AudioProcessingError(f"Gemini API error: {handshake_err}"),
    ):
        files = {"file": ("speech.wav", dummy_wav, "audio/wav")}
        response = client.post("/api/v1/audio/transcribe", files=files)

        assert response.status_code == 502
        payload = response.json()
        assert payload["success"] is False
        assert "handshake operation timed out" in payload["error"].lower()


def test_network_diagnostics_helper():
    """Verify that diagnostic network check executes and populates diagnostic keys."""
    from app.providers.gemini_provider import diagnose_network_transport

    diag = diagnose_network_transport()
    assert "dns_resolved" in diag
    assert "tcp_connected" in diag
    assert "tls_handshake" in diag
    assert diag["host"] == "generativelanguage.googleapis.com"
    assert diag["port"] == 443


def test_provider_override_planned_raises_503(client: TestClient, dummy_wav: bytes):
    """Attempting to use an unconfigured future provider returns 503 Provider Not Available."""
    files = {"file": ("speech.wav", dummy_wav, "audio/wav")}
    response = client.post(
        "/api/v1/audio/transcribe",
        files=files,
        data={"provider": "whisper"},
    )
    assert response.status_code == 503
    payload = response.json()
    assert payload["success"] is False
    assert "whisper" in payload["error"].lower()


# =========================================================================
# Direct Unit Tests for GeminiProvider Logic
# =========================================================================

def test_gemini_provider_placeholder_key_not_available():
    """Verify that placeholder API keys are recognized as unconfigured."""
    provider_placeholder = GeminiProvider(api_key="your_gemini_api_key_here")
    assert provider_placeholder.is_available() is False

    provider_empty = GeminiProvider(api_key="")
    assert provider_empty.is_available() is False

    provider_none = GeminiProvider(api_key=None)
    assert provider_none.is_available() is False


@pytest.mark.asyncio
async def test_gemini_provider_transcribe_direct_mock(dummy_wav: bytes):
    """Directly test GeminiProvider.transcribe parsing with a mocked GenAI Client."""
    provider = GeminiProvider(api_key="valid-mock-key-for-test", timeout_seconds=10)

    mock_response = MagicMock()
    mock_response.text = '{"text": "Good morning everybody.", "detected_language": "English"}'

    with patch.object(provider, "_client") as mock_client:
        mock_client.models.generate_content.return_value = mock_response

        result = await provider.transcribe(
            audio_bytes=dummy_wav,
            mime_type="audio/wav",
            language=None,
        )

        assert result.text == "Good morning everybody."
        assert result.detected_language == "English"
        assert result.confidence == 1.0


@pytest.mark.asyncio
async def test_gemini_provider_translate_telugu_direct_mock(dummy_wav: bytes):
    """Directly test GeminiProvider.translate with Telugu speech input and English target."""
    provider = GeminiProvider(api_key="valid-mock-key-for-test", timeout_seconds=10)

    mock_response = MagicMock()
    mock_response.text = json_str = (
        '{"translated_text": "How are the crops doing this season?", '
        '"source_language": "Telugu", '
        '"original_text": "ఈ సీజన్‌లో పంటలు ఎలా ఉన్నాయి?"}'
    )

    with patch.object(provider, "_client") as mock_client:
        mock_client.models.generate_content.return_value = mock_response

        result = await provider.translate(
            audio_bytes=dummy_wav,
            mime_type="audio/wav",
            target_language="English",
            source_language=None,  # test auto-detection
        )

        assert result.translated_text == "How are the crops doing this season?"
        assert result.source_language == "Telugu"
        assert result.target_language == "English"
        assert result.original_text == "ఈ సీజన్‌లో పంటలు ఎలా ఉన్నాయి?"
