"""Abstract interface definition for real-time live streaming audio providers."""

from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, Any, Optional
from app.schemas.live_audio import LiveTranslationEvent


class BaseLiveAudioProvider(ABC):
    """Abstract contract for live streaming audio translation providers.

    All live streaming implementations (e.g., Gemini Live, Seamless streaming,
    Whisper live) must inherit from this base class and implement all methods.
    """

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the unique identifier name for this live provider."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the active model name utilized by this provider instance."""
        pass

    @property
    @abstractmethod
    def is_connected(self) -> bool:
        """Return True if an active upstream session is currently established."""
        pass

    @abstractmethod
    async def connect(
        self,
        source_language: str = "auto",
        target_language: str = "English",
        session_id: Optional[str] = None,
    ) -> None:
        """Establish a live bidirectional session with the upstream AI provider.

        Args:
            source_language: Source language of the speaker or 'auto'.
            target_language: Desired target language for translation.
            session_id: Unique session ID for correlation and tracing.

        Raises:
            LiveAudioError: If connection cannot be established or model is unavailable.
        """
        pass

    @abstractmethod
    async def send_audio(self, audio_chunk: bytes) -> None:
        """Forward a raw PCM audio chunk to the upstream provider.

        Audio chunks must conform to 16 kHz, 16-bit signed LE, mono PCM.

        Args:
            audio_chunk: Raw PCM bytes.

        Raises:
            LiveAudioError: If not connected or transmission fails.
        """
        pass

    @abstractmethod
    async def send_audio_stream_end(self) -> None:
        """Signal to the upstream provider that audio input has ended.

        Triggers upstream model to finish processing remaining buffered audio
        and finalize all pending outputs.
        """
        pass

    @abstractmethod
    async def receive_events(self) -> AsyncIterator[LiveTranslationEvent]:
        """Asynchronously stream translation events produced by the upstream provider.

        Yields:
            LiveTranslationEvent: Streamed partial or final translation events.

        Raises:
            LiveAudioError: If the upstream session encounters an unrecoverable failure.
        """
        pass

    @abstractmethod
    async def close(self) -> None:
        """Gracefully terminate the upstream streaming session and release resources."""
        pass

    @abstractmethod
    def get_capabilities(self) -> Dict[str, Any]:
        """Return provider capabilities including supported languages, formats, and limits."""
        pass

    @abstractmethod
    async def check_health(self) -> Dict[str, Any]:
        """Verify provider availability and connection readiness."""
        pass
