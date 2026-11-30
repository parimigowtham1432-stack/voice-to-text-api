"""Centralized Live Session Manager for real-time audio translation."""

import asyncio
import logging
import time
from typing import Dict, Optional, List, Any

from app.config import Settings, get_settings
from app.interfaces.live_provider import BaseLiveAudioProvider
from app.providers.gemini_live_provider import GeminiLiveProvider
from app.schemas.live_audio import (
    LiveTranslationEvent,
    LiveErrorEvent,
    LiveSessionEndedEvent,
)
from app.core.exceptions import (
    LiveAudioError,
    LiveSessionTimeoutError,
    LiveSessionLimitError,
    ProviderNotAvailableError,
)

logger = logging.getLogger("universal_audio_translation.services.live_manager")


class LiveSession:
    """State tracking for a single active real-time streaming translation session."""

    def __init__(
        self,
        session_id: str,
        provider: BaseLiveAudioProvider,
        source_language: str,
        target_language: str,
        max_duration_seconds: int,
        max_chunk_size_bytes: int,
    ):
        self.session_id = session_id
        self.provider = provider
        self.source_language = source_language
        self.target_language = target_language
        self.max_duration_seconds = max_duration_seconds
        self.max_chunk_size_bytes = max_chunk_size_bytes
        self.created_at = time.time()
        self.is_active = True
        self.total_bytes = 0
        self.event_queue: asyncio.Queue = asyncio.Queue()
        self.consumer_task: Optional[asyncio.Task] = None

    @property
    def elapsed_seconds(self) -> float:
        return time.time() - self.created_at

    @property
    def is_expired(self) -> bool:
        return self.elapsed_seconds > self.max_duration_seconds


class LiveManager:
    """Manages real-time live streaming sessions and routes audio to live providers."""

    def __init__(self, settings: Optional[Settings] = None):
        self._settings = settings or get_settings()
        self._sessions: Dict[str, LiveSession] = {}
        self._lock = asyncio.Lock()

    def create_provider(self, provider_name: Optional[str] = None) -> BaseLiveAudioProvider:
        """Instantiate a new live audio provider instance."""
        target_provider = (provider_name or self._settings.LIVE_PROVIDER).lower()

        if target_provider == "gemini":
            return GeminiLiveProvider(
                api_key=self._settings.GEMINI_API_KEY,
                model_name=self._settings.GEMINI_LIVE_MODEL,
                timeout_seconds=self._settings.GEMINI_TIMEOUT_SECONDS,
            )

        raise ProviderNotAvailableError(
            f"Live streaming provider '{target_provider}' is not supported. "
            f"Configured options: gemini"
        )

    async def start_session(
        self,
        session_id: str,
        source_language: str = "auto",
        target_language: str = "English",
        provider_name: Optional[str] = None,
    ) -> LiveSession:
        """Create and initialize a new live streaming session.

        Args:
            session_id: Unique session UUID.
            source_language: Language spoken by client or 'auto'.
            target_language: Desired target language.
            provider_name: Optional override for default live provider.

        Returns:
            LiveSession: The active session state object.

        Raises:
            LiveSessionLimitError: When concurrent session limit is exceeded.
            LiveAudioError: If provider connection fails.
        """
        async with self._lock:
            if len(self._sessions) >= self._settings.MAX_CONCURRENT_LIVE_SESSIONS:
                logger.warning(
                    "Concurrent live session limit reached (%d)",
                    self._settings.MAX_CONCURRENT_LIVE_SESSIONS,
                )
                raise LiveSessionLimitError(
                    f"Max concurrent sessions limit ({self._settings.MAX_CONCURRENT_LIVE_SESSIONS}) reached"
                )

            provider = self.create_provider(provider_name)

            session = LiveSession(
                session_id=session_id,
                provider=provider,
                source_language=source_language,
                target_language=target_language,
                max_duration_seconds=self._settings.LIVE_MAX_SESSION_SECONDS,
                max_chunk_size_bytes=self._settings.MAX_AUDIO_CHUNK_SIZE_BYTES,
            )

            # Establish upstream session
            await provider.connect(
                source_language=source_language,
                target_language=target_language,
                session_id=session_id,
            )

            # Start background event consumer task
            session.consumer_task = asyncio.create_task(
                self._stream_provider_events(session)
            )

            self._sessions[session_id] = session
            logger.info("Live session '%s' registered and active", session_id)
            return session

    async def _stream_provider_events(self, session: LiveSession) -> None:
        """Background coroutine consuming upstream provider events and queuing them."""
        try:
            async for event in session.provider.receive_events():
                if not session.is_active:
                    break
                await session.event_queue.put(event)
        except asyncio.CancelledError:
            logger.debug("Provider event consumer cancelled for session %s", session.session_id)
        except Exception as exc:
            if session.is_active:
                logger.error("Error in live event stream for session %s: %s", session.session_id, exc)
                error_event = LiveErrorEvent(
                    message=f"Live stream error: {type(exc).__name__}",
                    code="UPSTREAM_ERROR",
                )
                await session.event_queue.put(error_event)

    async def push_audio(self, session_id: str, audio_chunk: bytes) -> None:
        """Forward an incoming audio chunk to the upstream provider."""
        session = self._sessions.get(session_id)
        if not session or not session.is_active:
            raise LiveAudioError(f"Session '{session_id}' is not active or has ended", status_code=400)

        # Enforce maximum session duration
        if session.is_expired:
            logger.warning("Session '%s' exceeded max duration (%d s)", session_id, session.max_duration_seconds)
            await self.close_session(session_id, reason="Maximum session duration exceeded")
            raise LiveSessionTimeoutError()

        # Enforce maximum chunk size
        if len(audio_chunk) > session.max_chunk_size_bytes:
            raise LiveAudioError(
                f"Audio chunk size ({len(audio_chunk)} bytes) exceeds maximum "
                f"allowed ({session.max_chunk_size_bytes} bytes)",
                status_code=400,
            )

        if len(audio_chunk) == 0:
            return

        session.total_bytes += len(audio_chunk)
        await session.provider.send_audio(audio_chunk)

    async def flush_audio_end(self, session_id: str) -> None:
        """Signal upstream audio stream end to flush remaining model output."""
        session = self._sessions.get(session_id)
        if not session or not session.is_active:
            return
        logger.info("Signaling audio_stream_end for session '%s'", session_id)
        try:
            await session.provider.send_audio_stream_end()
        except Exception as exc:
            logger.debug("Notice on provider flush_audio_end for %s: %s", session_id, exc)

    async def close_session(self, session_id: str, reason: str = "Client disconnected") -> None:
        """Safely close and clean up a live session."""
        async with self._lock:
            session = self._sessions.pop(session_id, None)

        if not session:
            return

        session.is_active = False

        # Cancel event consumer
        if session.consumer_task and not session.consumer_task.done():
            session.consumer_task.cancel()
            try:
                await session.consumer_task
            except asyncio.CancelledError:
                pass

        # Close provider upstream connection
        try:
            await session.provider.close()
        except Exception as exc:
            logger.debug("Error during provider closure for %s: %s", session_id, exc)

        # Emit session ended event to queue
        try:
            await session.event_queue.put(
                LiveSessionEndedEvent(session_id=session_id, reason=reason)
            )
        except Exception:
            pass

        logger.info(
            "Live session '%s' closed. Reason: %s. Total bytes: %d, Elapsed: %.1fs",
            session_id,
            reason,
            session.total_bytes,
            session.elapsed_seconds,
        )

    def get_session(self, session_id: str) -> Optional[LiveSession]:
        return self._sessions.get(session_id)

    def get_active_session_count(self) -> int:
        return len(self._sessions)

    def get_active_sessions(self) -> List[str]:
        return list(self._sessions.keys())


# Singleton instance
_live_manager_instance: Optional[LiveManager] = None


def get_live_manager() -> LiveManager:
    """Return the singleton instance of LiveManager."""
    global _live_manager_instance
    if _live_manager_instance is None:
        _live_manager_instance = LiveManager()
    return _live_manager_instance
