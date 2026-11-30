"""Schemas for real-time live audio translation and WebSocket protocol."""

from typing import Literal, Optional, List
from pydantic import BaseModel, Field


class LiveClientStartMessage(BaseModel):
    """Initial session initialization message sent by the client."""

    type: Literal["start"] = Field(
        ...,
        description="Message type must be 'start'",
    )
    source_language: str = Field(
        default="auto",
        description="Source spoken language (e.g., 'Telugu', 'Hindi', 'auto')",
    )
    target_language: str = Field(
        default="English",
        description="Target translated language (default: 'English')",
    )


class LiveClientStopMessage(BaseModel):
    """Optional message sent by client to indicate end of speech/session."""

    type: Literal["stop"] = Field(
        default="stop",
        description="Message type must be 'stop'",
    )


class LiveSessionStartedEvent(BaseModel):
    """Event sent to client once upstream live connection is confirmed."""

    type: Literal["session_started"] = "session_started"
    session_id: str = Field(..., description="Unique live session identifier")


class LiveTranslationEvent(BaseModel):
    """Live translation event containing streaming partial or finalized translation."""

    type: Literal["translation"] = "translation"
    status: Literal["partial", "final"] = Field(
        ...,
        description="'partial' for in-progress stream, 'final' for committed segment",
    )
    source_language: Optional[str] = Field(
        default=None,
        description="Detected or specified source language name or BCP-47 code",
    )
    target_language: str = Field(
        default="English",
        description="Target language of the translated text",
    )
    text: str = Field(
        ...,
        description="Translated text segment",
    )
    original_text: Optional[str] = Field(
        default=None,
        description="Original speech transcription if available from the model",
    )


class LiveErrorEvent(BaseModel):
    """Error notification sent to client over the WebSocket."""

    type: Literal["error"] = "error"
    message: str = Field(..., description="Sanitized human-readable error description")
    code: Optional[str] = Field(default=None, description="Error code or category")


class LiveSessionEndedEvent(BaseModel):
    """Notification sent before WebSocket closes."""

    type: Literal["session_ended"] = "session_ended"
    session_id: str = Field(..., description="Session identifier that was ended")
    reason: Optional[str] = Field(
        default="Session finished",
        description="Reason for session closure",
    )
