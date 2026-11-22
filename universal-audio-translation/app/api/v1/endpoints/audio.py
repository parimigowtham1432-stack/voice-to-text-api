"""Model-independent audio translation and transcription endpoints."""

import time
from typing import Optional
from fastapi import APIRouter, File, Form, UploadFile

from app.api.deps import ModelManagerDep, SettingsDep
from app.core.exceptions import InvalidAudioError, UnsupportedFormatError
from app.schemas.audio import (
    TranscriptionData,
    TranscriptionResponse,
    TranslationData,
    TranslationResponse,
)
from app.schemas.common import ResponseMetadata

router = APIRouter()

SUPPORTED_MIME_PREFIXES = ("audio/", "video/mp4", "video/webm")


def _validate_audio_upload(file: UploadFile, max_size_bytes: int) -> str:
    """Validate audio MIME type."""
    content_type = file.content_type or ""
    if not any(content_type.startswith(p) for p in SUPPORTED_MIME_PREFIXES):
        # Fallback to extension check if content-type is octet-stream or empty
        filename = (file.filename or "").lower()
        valid_extensions = (".wav", ".mp3", ".ogg", ".flac", ".m4a", ".webm", ".aac")
        if not any(filename.endswith(ext) for ext in valid_extensions):
            raise UnsupportedFormatError(
                f"Unsupported audio media type '{content_type}'. "
                f"Expected audio format such as wav, mp3, ogg, flac, m4a, or webm."
            )
        # Infer MIME type from extension
        ext_to_mime = {
            ".wav": "audio/wav",
            ".mp3": "audio/mpeg",
            ".ogg": "audio/ogg",
            ".flac": "audio/flac",
            ".m4a": "audio/m4a",
            ".webm": "audio/webm",
            ".aac": "audio/aac",
        }
        for ext, mime in ext_to_mime.items():
            if filename.endswith(ext):
                return mime

    return content_type


@router.post(
    "/translate",
    response_model=TranslationResponse,
    summary="Translate Audio to Target Language",
    description=(
        "Model-independent audio translation endpoint. Upload spoken audio and specify target language. "
        "Directly processed by the configured AI provider without routing coupling."
    ),
)
async def translate_audio(
    model_manager: ModelManagerDep,
    settings: SettingsDep,
    file: UploadFile = File(..., description="Audio file binary upload (wav, mp3, ogg, m4a, flac, webm)"),
    target_language: str = Form(..., description="Desired target language for translation (e.g. 'Spanish', 'Hindi', 'en')"),
    source_language: Optional[str] = Form(None, description="Optional source language if known; auto-detected if omitted"),
    provider: Optional[str] = Form(None, description="Optional provider override (e.g. 'gemini', 'whisper')"),
) -> TranslationResponse:
    start_time = time.perf_counter()

    try:
        mime_type = _validate_audio_upload(file, settings.MAX_AUDIO_SIZE_BYTES)
        audio_bytes = await file.read()

        if not audio_bytes or len(audio_bytes) == 0:
            raise InvalidAudioError("Uploaded audio file is empty.")

        if len(audio_bytes) > settings.MAX_AUDIO_SIZE_BYTES:
            raise InvalidAudioError(
                f"Uploaded file exceeds maximum limit of {settings.MAX_AUDIO_SIZE_BYTES // (1024 * 1024)} MB."
            )

        result, used_provider, used_model = await model_manager.translate(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            target_language=target_language,
            source_language=source_language,
            provider_id=provider,
        )
    finally:
        await file.close()

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return TranslationResponse(
        success=True,
        data=result,
        metadata=ResponseMetadata(
            provider=used_provider,
            model=used_model,
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )


@router.post(
    "/transcribe",
    response_model=TranscriptionResponse,
    summary="Transcribe Audio to Text",
    description=(
        "Model-independent verbatim audio transcription. "
        "Processed by the configured AI provider in a provider-agnostic manner."
    ),
)
async def transcribe_audio(
    model_manager: ModelManagerDep,
    settings: SettingsDep,
    file: UploadFile = File(..., description="Audio file binary upload (wav, mp3, ogg, m4a, flac, webm)"),
    language: Optional[str] = Form(None, description="Optional language hint for transcription"),
    provider: Optional[str] = Form(None, description="Optional provider override (e.g. 'gemini', 'whisper')"),
) -> TranscriptionResponse:
    start_time = time.perf_counter()

    try:
        mime_type = _validate_audio_upload(file, settings.MAX_AUDIO_SIZE_BYTES)
        audio_bytes = await file.read()

        if not audio_bytes or len(audio_bytes) == 0:
            raise InvalidAudioError("Uploaded audio file is empty.")

        if len(audio_bytes) > settings.MAX_AUDIO_SIZE_BYTES:
            raise InvalidAudioError(
                f"Uploaded file exceeds maximum limit of {settings.MAX_AUDIO_SIZE_BYTES // (1024 * 1024)} MB."
            )

        result, used_provider, used_model = await model_manager.transcribe(
            audio_bytes=audio_bytes,
            mime_type=mime_type,
            language=language,
            provider_id=provider,
        )
    finally:
        await file.close()

    elapsed_ms = (time.perf_counter() - start_time) * 1000

    return TranscriptionResponse(
        success=True,
        data=result,
        metadata=ResponseMetadata(
            provider=used_provider,
            model=used_model,
            processing_time_ms=round(elapsed_ms, 2),
        ),
    )
