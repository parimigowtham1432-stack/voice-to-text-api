"""Tests for capabilities discovery endpoint."""

from fastapi.testclient import TestClient


def test_capabilities_endpoint(client: TestClient):
    response = client.get("/api/v1/capabilities")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True

    data = payload["data"]
    assert data["active_provider"] == "gemini"
    assert "gemini" in data["all_registered_providers"]
    assert "whisper" in data["all_registered_providers"]
    assert "seamless_m4t" in data["all_registered_providers"]
    assert "google_speech" in data["all_registered_providers"]

    active_caps = data["active_capabilities"]
    assert "transcribe" in active_caps["supported_tasks"]
    assert "translate" in active_caps["supported_tasks"]
    assert "audio/wav" in active_caps["supported_audio_formats"]
    assert "audio/mpeg" in active_caps["supported_audio_formats"]

    assert "gemini" in data["providers"]
    assert "whisper" in data["providers"]
    assert "seamless_m4t" in data["providers"]
    assert "google_speech" in data["providers"]
