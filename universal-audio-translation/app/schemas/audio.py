"""Audio transcription and translation data schemas."""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from app.schemas.common import StandardResponse


class AudioSegment(BaseModel):
    """Segment level timestamp and text data if supported by provider."""

    start_seconds: Optional[float] = Field(default=None, description="Start timestamp in seconds")
    end_seconds: Optional[float] = Field(default=None, description="End timestamp in seconds")
    text: str = Field(..., description="Text segment")


class TranscriptionData(BaseModel):
    """Transcription result payload."""

    text: str = Field(..., description="Full transcribed text from the audio")
    detected_language: Optional[str] = Field(
        default=None,
        description="Detected language code or name if requested/available",
    )
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence score between 0.0 and 1.0 if provided",
    )
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Audio duration in seconds if known",
    )
    segments: Optional[List[AudioSegment]] = Field(
        default=None,
        description="Optional list of transcript segments",
    )


class TranslationData(BaseModel):
    """Translation result payload."""

    translated_text: str = Field(..., description="Translated text in target language")
    target_language: str = Field(..., description="Target language of the translation")
    source_language: Optional[str] = Field(
        default=None,
        description="Detected or specified source language",
    )
    original_text: Optional[str] = Field(
        default=None,
        description="Original speech transcription if extracted during translation",
    )
    confidence: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Confidence score if provided",
    )
    duration_seconds: Optional[float] = Field(
        default=None,
        description="Audio duration in seconds if known",
    )


class TranscriptionResponse(StandardResponse[TranscriptionData]):
    """Standardized response model for audio transcription."""
    pass


class TranslationResponse(StandardResponse[TranslationData]):
    """Standardized response model for audio translation."""
    pass
