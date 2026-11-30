"""Real-time live streaming audio translation WebSocket endpoint."""

import asyncio
import json
import logging
import uuid
from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError

from app.schemas.live_audio import (
    LiveClientStartMessage,
    LiveSessionStartedEvent,
    LiveErrorEvent,
    LiveSessionEndedEvent,
)
from app.services.live_manager import get_live_manager, LiveManager
from app.core.exceptions import (
    LiveAudioError,
    LiveSessionTimeoutError,
    LiveSessionLimitError,
    ProviderNotAvailableError,
)

logger = logging.getLogger("universal_audio_translation.api.live_audio")

router = APIRouter()


@router.websocket("/live")
async def websocket_live_audio(
    websocket: WebSocket,
):
    """Real-time live streaming voice translation endpoint.

    Flow:
    1. Client connects via WebSocket.
    2. Client sends initial JSON configuration:
       {"type": "start", "source_language": "auto", "target_language": "English"}
    3. Server confirms session establishment:
       {"type": "session_started", "session_id": "<uuid>"}
    4. Client continuously sends raw PCM binary audio chunks (16kHz, mono, 16-bit LE).
    5. Server streams back real-time partial and final translation events:
       {"type": "translation", "status": "partial"|"final", "text": "...", ...}
    6. Session terminates upon client disconnect, 'stop' message, or max duration.
    """
    await websocket.accept()
    live_manager: LiveManager = get_live_manager()
    session_id: str = str(uuid.uuid4())
    session = None

    try:
        # Phase 1: Wait for initial handshake start message (timeout: 15 seconds)
        try:
            init_text = await asyncio.wait_for(websocket.receive_text(), timeout=15.0)
            init_data = json.loads(init_text)
            start_msg = LiveClientStartMessage.model_validate(init_data)
        except asyncio.TimeoutError:
            logger.warning("Live WebSocket handshake timed out waiting for start message")
            await websocket.send_json(
                LiveErrorEvent(
                    message="Handshake timeout: expected 'start' message within 15 seconds",
                    code="HANDSHAKE_TIMEOUT",
                ).model_dump()
            )
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
        except (json.JSONDecodeError, ValidationError) as exc:
            logger.warning("Invalid live start message: %s", exc)
            await websocket.send_json(
                LiveErrorEvent(
                    message="Invalid start message format. Expected: {'type': 'start', 'source_language': 'auto', 'target_language': 'English'}",
                    code="INVALID_START_MESSAGE",
                ).model_dump()
            )
            await websocket.close(code=status.WS_1003_UNSUPPORTED_DATA)
            return

        # Phase 2: Start live session with provider
        try:
            session = await live_manager.start_session(
                session_id=session_id,
                source_language=start_msg.source_language,
                target_language=start_msg.target_language,
            )
            # Confirm session started
            started_event = LiveSessionStartedEvent(session_id=session_id)
            await websocket.send_json(started_event.model_dump())
        except (LiveSessionLimitError, ProviderNotAvailableError, LiveAudioError) as exc:
            logger.error("Failed to initialize live session %s: %s", session_id, exc)
            await websocket.send_json(
                LiveErrorEvent(message=str(exc), code="INITIALIZATION_FAILED").model_dump()
            )
            await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
            return

        # Phase 3: Bidirectional streaming loops
        stop_requested = asyncio.Event()

        async def send_events_to_client():
            """Reads queued translation and error events and writes to the WebSocket."""
            while True:
                try:
                    event = await session.event_queue.get()
                    await websocket.send_json(event.model_dump())
                    if isinstance(event, LiveSessionEndedEvent):
                        break
                except Exception as e:
                    logger.debug("Event dispatch stopped for session %s: %s", session_id, e)
                    break

        async def receive_audio_from_client():
            """Receives audio chunks or control messages from client WebSocket."""
            try:
                while not stop_requested.is_set():
                    msg = await websocket.receive()
                    msg_type = msg.get("type")

                    if msg_type == "websocket.disconnect":
                        break

                    # Binary PCM audio chunk
                    if "bytes" in msg and msg["bytes"]:
                        chunk = msg["bytes"]
                        try:
                            await live_manager.push_audio(session_id, chunk)
                        except LiveSessionTimeoutError as exc:
                            await websocket.send_json(
                                LiveErrorEvent(message=str(exc), code="SESSION_TIMEOUT").model_dump()
                            )
                            break
                        except LiveAudioError as exc:
                            await websocket.send_json(
                                LiveErrorEvent(message=str(exc), code="AUDIO_ERROR").model_dump()
                            )
                            break

                    # JSON Control message
                    elif "text" in msg and msg["text"]:
                        try:
                            data = json.loads(msg["text"])
                            if data.get("type") == "stop":
                                logger.info(
                                    "Client requested stop for session %s, flushing remaining audio",
                                    session_id,
                                )
                                await live_manager.flush_audio_end(session_id)
                                break
                        except json.JSONDecodeError:
                            pass
            finally:
                stop_requested.set()

        # Run receiver and sender
        send_task = asyncio.create_task(send_events_to_client())
        recv_task = asyncio.create_task(receive_audio_from_client())

        # Wait for receiver (client sends stop or disconnects)
        await recv_task
        stop_requested.set()

        # Close session and queue LiveSessionEndedEvent
        if session:
            await live_manager.close_session(session_id, reason="Session ended by client")

        try:
            await asyncio.wait_for(send_task, timeout=3.0)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            send_task.cancel()

    except WebSocketDisconnect:
        logger.info("Client disconnected WebSocket for session %s", session_id)
    except Exception as exc:
        logger.error("Unhandled error in live audio WebSocket %s: %s", session_id, exc)
    finally:
        # Phase 4: Guaranteed cleanup
        if session:
            await live_manager.close_session(session_id, reason="WebSocket closed")
        try:
            await websocket.close()
        except Exception:
            pass
