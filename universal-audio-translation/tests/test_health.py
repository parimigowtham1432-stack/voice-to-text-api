"""Tests for health check endpoint."""

from fastapi.testclient import TestClient


def test_health_check_endpoint(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["success"] is True
    assert "data" in payload
    assert "metadata" in payload

    data = payload["data"]
    assert "status" in data
    assert "active_provider" in data
    assert "registered_providers_count" in data
    assert data["registered_providers_count"] >= 4

    metadata = payload["metadata"]
    assert "timestamp" in metadata
    assert "processing_time_ms" in metadata
