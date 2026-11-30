"""Automated unit tests for real-time live audio translation and WebSocket protocol."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.interfaces.live_provider import BaseLiveAudioProvider
from app.schemas.live_audio import LiveTranslationEvent
from app.services.live_manager import LiveManager, LiveSession, get_live_manager
from app.core.exceptions import (
    LiveAudioError,
    LiveSessionLimitError,
    LiveSessionTimeoutError,
    ProviderNotAvailableError,
)


class MockLiveProvider(BaseLiveAudioProvider):
    """Mock live audio provider for unit testing without upstream API calls."""

    def __init__(self, fail_connect: bool = False):
        self._fail_connect = fail_connect
        self._connected = False
        self._sent_chunks = []
        self._event_queue = asyncio.Queue()

    @property
    def provider_name(self) -> str:
        return "mock_live"

    @property
    def model_name(self) -> str:
        return "mock-live-v1"

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def connect(
        self,
        source_language: str = "auto",
        target_language: str = "English",
        session_id=None,
    ) -> None:
        if self._fail_connect:
            raise LiveAudioError("Simulated upstream provider connection failure")
        self._connected = True

    async def send_audio(self, audio_chunk: bytes) -> None:
        if not self._connected:
            raise LiveAudioError("Not connected")
        self._sent_chunks.append(audio_chunk)

    async def receive_events(self):
        while self._connected:
            try:
                event = await asyncio.wait_for(self._event_queue.get(), timeout=0.1)
                yield event
            except asyncio.TimeoutError:
                continue

    async def close(self) -> None:
        self._connected = False

    def get_capabilities(self):
        return {"provider": "mock", "streaming": True}

    async def check_health(self):
        return {"status": "healthy"}

    def simulate_event(self, event: LiveTranslationEvent):
        self._event_queue.put_nowait(event)


# =========================================================================
# Unit Tests for LiveManager
# =========================================================================

@pytest.mark.asyncio
async def test_live_manager_session_lifecycle():
    """Verify session creation, audio pushing, and clean closure."""
    manager = LiveManager()
    mock_provider = MockLiveProvider()

    with patch.object(manager, "create_provider", return_value=mock_provider):
        session = await manager.start_session(
            session_id="test-session-1",
            source_language="Telugu",
            target_language="English",
        )
        assert session.session_id == "test-session-1"
        assert session.is_active is True
        assert manager.get_active_session_count() == 1

        # Push valid PCM chunk
        pcm_chunk = b"\x00\x01" * 1600  # 3200 bytes
        await manager.push_audio("test-session-1", pcm_chunk)
        assert len(mock_provider._sent_chunks) == 1
        assert session.total_bytes == 3200

        # Close session
        await manager.close_session("test-session-1", reason="Test ended")
        assert manager.get_active_session_count() == 0
        assert session.is_active is False
        assert mock_provider.is_connected is False


@pytest.mark.asyncio
async def test_live_manager_chunk_size_limit():
    """Verify that chunks exceeding the limit raise an error."""
    manager = LiveManager()
    mock_provider = MockLiveProvider()

    with patch.object(manager, "create_provider", return_value=mock_provider):
        await manager.start_session(session_id="test-session-large")
        oversized = b"\x00" * 70000  # Exceeds 65536 bytes limit

        with pytest.raises(LiveAudioError) as exc_info:
            await manager.push_audio("test-session-large", oversized)
        assert "exceeds maximum allowed" in str(exc_info.value)

        await manager.close_session("test-session-large")


@pytest.mark.asyncio
async def test_live_manager_session_timeout():
    """Verify session duration timeout enforcement."""
    manager = LiveManager()
    mock_provider = MockLiveProvider()

    with patch.object(manager, "create_provider", return_value=mock_provider):
        session = await manager.start_session(session_id="test-session-timeout")
        # Simulate elapsed time > max duration
        session.created_at = session.created_at - 1000

        with pytest.raises(LiveSessionTimeoutError):
            await manager.push_audio("test-session-timeout", b"\x00\x01" * 100)


@pytest.mark.asyncio
async def test_live_manager_concurrent_session_limit():
    """Verify server cap on concurrent live sessions."""
    manager = LiveManager()
    manager._settings.MAX_CONCURRENT_LIVE_SESSIONS = 2

    with patch.object(manager, "create_provider", return_value=MockLiveProvider()):
        await manager.start_session("session-1")
        await manager.start_session("session-2")

        with pytest.raises(LiveSessionLimitError):
            await manager.start_session("session-3")

        await manager.close_session("session-1")
        await manager.close_session("session-2")


# =========================================================================
# Unit Tests for WebSocket /api/v1/audio/live
# =========================================================================

def test_websocket_invalid_handshake():
    """Verify WebSocket rejection when handshake payload is invalid."""
    client = TestClient(app)
    with client.websocket_connect("/api/v1/audio/live") as websocket:
        # Send non-JSON or invalid start message
        websocket.send_text("INVALID_NON_JSON")
        resp = websocket.receive_json()
        assert resp["type"] == "error"
        assert resp["code"] == "INVALID_START_MESSAGE"


def test_websocket_missing_type_in_start():
    """Verify WebSocket rejection when start message is missing type."""
    client = TestClient(app)
    with client.websocket_connect("/api/v1/audio/live") as websocket:
        websocket.send_json({"wrong": "message"})
        resp = websocket.receive_json()
        assert resp["type"] == "error"
        assert resp["code"] == "INVALID_START_MESSAGE"


def test_websocket_successful_session_and_events():
    """Verify complete WebSocket streaming lifecycle with partial and final events."""
    mock_provider = MockLiveProvider()
    live_manager = get_live_manager()

    with patch.object(live_manager, "create_provider", return_value=mock_provider):
        client = TestClient(app)
        with client.websocket_connect("/api/v1/audio/live") as websocket:
            # Step 1: Send valid start message
            websocket.send_json({
                "type": "start",
                "source_language": "Telugu",
                "target_language": "English",
            })

            # Step 2: Receive session_started confirmation
            start_resp = websocket.receive_json()
            assert start_resp["type"] == "session_started"
            assert "session_id" in start_resp

            # Step 3: Stream binary PCM audio
            pcm_chunk = b"\x00\x02" * 1600
            websocket.send_bytes(pcm_chunk)

            # Step 4: Simulate partial translation event from provider
            mock_provider.simulate_event(
                LiveTranslationEvent(
                    type="translation",
                    status="partial",
                    source_language="Telugu",
                    target_language="English",
                    text="Hello this is partial",
                )
            )
            event_1 = websocket.receive_json()
            assert event_1["type"] == "translation"
            assert event_1["status"] == "partial"
            assert event_1["text"] == "Hello this is partial"
            assert event_1["source_language"] == "Telugu"

            # Step 5: Simulate finalized translation event from provider
            mock_provider.simulate_event(
                LiveTranslationEvent(
                    type="translation",
                    status="final",
                    source_language="Telugu",
                    target_language="English",
                    text="Hello this is final translation segment.",
                    original_text="నమస్కారం",
                )
            )
            event_2 = websocket.receive_json()
            assert event_2["type"] == "translation"
            assert event_2["status"] == "final"
            assert event_2["text"] == "Hello this is final translation segment."
            assert event_2["original_text"] == "నమస్కారం"

            # Step 6: Send stop message
            websocket.send_json({"type": "stop"})


def test_websocket_provider_connection_failure():
    """Verify proper error response when upstream provider connection fails."""
    mock_provider = MockLiveProvider(fail_connect=True)
    live_manager = get_live_manager()

    with patch.object(live_manager, "create_provider", return_value=mock_provider):
        client = TestClient(app)
        with client.websocket_connect("/api/v1/audio/live") as websocket:
            websocket.send_json({
                "type": "start",
                "source_language": "auto",
                "target_language": "English",
            })
            resp = websocket.receive_json()
            assert resp["type"] == "error"
            assert resp["code"] == "INITIALIZATION_FAILED"
