"""Generate sample audio files for manual and automated API testing."""

import math
import os
import struct

SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "samples")


def make_wav_sine_tone(
    filename: str,
    frequency: float = 440.0,
    duration_sec: float = 1.0,
    sample_rate: int = 16000,
) -> str:
    """Generate a clean PCM WAV audio file with a sinusoidal tone."""
    os.makedirs(SAMPLES_DIR, exist_ok=True)
    filepath = os.path.join(SAMPLES_DIR, filename)

    num_samples = int(duration_sec * sample_rate)
    data_size = num_samples * 2  # 16-bit = 2 bytes per sample

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,               # Subchunk1Size (16 for PCM)
        1,                # AudioFormat (1 = PCM)
        1,                # Channels (1 = Mono)
        sample_rate,      # SampleRate
        sample_rate * 2,  # ByteRate
        2,                # BlockAlign
        16,               # BitsPerSample
        b"data",
        data_size,
    )

    with open(filepath, "wb") as f:
        f.write(header)
        for i in range(num_samples):
            t = i / sample_rate
            sample_val = int(32767.0 * 0.4 * math.sin(2.0 * math.pi * frequency * t))
            f.write(struct.pack("<h", sample_val))

    print(f"Generated: {filepath} ({os.path.getsize(filepath)} bytes)")
    return filepath


def main():
    os.makedirs(SAMPLES_DIR, exist_ok=True)

    # 1. Empty audio file (0 bytes)
    empty_file = os.path.join(SAMPLES_DIR, "empty.wav")
    with open(empty_file, "wb") as f:
        pass
    print(f"Generated empty file: {empty_file}")

    # 2. Unsupported format (.txt file)
    text_file = os.path.join(SAMPLES_DIR, "unsupported.txt")
    with open(text_file, "w", encoding="utf-8") as f:
        f.write("This is a plain text file, not an audio file.")
    print(f"Generated unsupported format file: {text_file}")

    # 3. English sample placeholder tone (16kHz WAV)
    make_wav_sine_tone("english_sample.wav", frequency=440.0, duration_sec=1.5)

    # 4. Telugu sample placeholder tone (16kHz WAV)
    make_wav_sine_tone("telugu_sample.wav", frequency=523.25, duration_sec=1.5)

    print("\nAll sample test files ready in:", SAMPLES_DIR)


if __name__ == "__main__":
    main()
