"""Tests for model registry endpoints."""

from fastapi.testclient import TestClient


def test_list_models_endpoint(client: TestClient):
    response = client.get("/api/v1/models")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True

    data = payload["data"]
    assert data["total"] >= 4
    model_ids = [m["provider"] for m in data["models"]]
    assert "gemini" in model_ids
    assert "whisper" in model_ids
    assert "seamless_m4t" in model_ids
    assert "google_speech" in model_ids

    # Verify Gemini model is marked default
    gemini_model = next(m for m in data["models"] if m["provider"] == "gemini")
    assert gemini_model["is_default"] is True
    assert "transcribe" in gemini_model["supported_tasks"]
    assert "translate" in gemini_model["supported_tasks"]


def test_active_model_endpoint(client: TestClient):
    response = client.get("/api/v1/models/active")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True

    data = payload["data"]
    assert data["provider"] == "gemini"
    assert "transcribe" in data["supported_tasks"]
    assert "translate" in data["supported_tasks"]
    assert "model_name" in data["parameters"]
