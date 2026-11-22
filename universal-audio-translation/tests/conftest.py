"""Pytest fixtures and test utilities."""

import struct
from typing import Generator
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.services.model_manager import get_model_manager, ModelManager


def generate_dummy_wav_bytes(duration_seconds: float = 0.5, sample_rate: int = 8000) -> bytes:
    """Generate a valid minimal PCM WAV audio byte buffer for testing."""
    num_samples = int(duration_seconds * sample_rate)
    data_size = num_samples * 2
    riff_header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,               # Subchunk1Size (16 for PCM)
        1,                # AudioFormat (1 = PCM)
        1,                # NumChannels (1 = Mono)
        sample_rate,      # SampleRate
        sample_rate * 2,  # ByteRate
        2,                # BlockAlign
        16,               # BitsPerSample
        b"data",
        data_size,
    )
    return riff_header + (b"\x00" * data_size)


@pytest.fixture
def dummy_wav() -> bytes:
    """Return valid dummy WAV audio bytes."""
    return generate_dummy_wav_bytes()


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """TestClient fixture for FastAPI application."""
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def model_manager() -> ModelManager:
    """Retrieve the central model manager."""
    return get_model_manager()
