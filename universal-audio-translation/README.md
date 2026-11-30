# Universal Audio Translation API

A model-independent, production-grade audio translation and speech-to-text REST API built with **Python 3.11** and **FastAPI**, powered by **Google Gemini** multimodal AI via the official `google-genai` SDK.

---

## 🌟 Key Features

- **Model-Independent Architecture:** Centralized `ModelManager` and abstract `BaseAudioProvider` decouple HTTP endpoints from specific AI providers.
- **Direct Speech-to-Text & Cross-Lingual Translation:** Native multimodal audio processing using Google Gemini with structured Pydantic schemas.
- **Language Auto-Detection:** Automatically detects spoken language (including English, Telugu, Hindi, Spanish, French, etc.) and translates into any requested target language.
- **Extensible Provider Registry:** Pre-configured provider interfaces and plug-in stubs for **OpenAI Whisper**, **Meta SeamlessM4T**, and **Google Cloud Speech**.
- **Unified Standard Envelope:** Every API response adheres to a strict schema with execution metadata, provider tracking, and millisecond processing metrics.
- **Enterprise Security & Clean Resource Management:** Sensitive API keys are masked in logs, loaded strictly from `.env`/environment variables, and uploaded audio file handles are guaranteed to close and unlink immediately.
- **Production Ready:** Full test suite with unit, integration, and mock tests covering error cases, timeouts, and live Gemini verification.

---

## 🏗️ Architecture Overview

```
                                    +-----------------------+
                                    |   Client / Frontend   |
                                    +-----------+-----------+
                                                | HTTP Requests
                                                v
                                    +-----------------------+
                                    |    FastAPI Routers    |
                                    |     (/api/v1/...)     |
                                    +-----------+-----------+
                                                |
                                                v
                                    +-----------------------+
                                    |     ModelManager      |
                                    | (Provider Abstraction)|
                                    +-----------+-----------+
                                                |
             +-----------------------+----------+----------+-----------------------+
             |                       |                     |                       |
             v                       v                     v                       v
    +-----------------+     +-----------------+   +-----------------+    +-------------------+
    | GeminiProvider  |     | WhisperProvider |   | SeamlessProvider|    |GoogleSpeechProv...|
    | (google-genai)  |     |    (Planned)    |   |    (Planned)    |    |     (Planned)     |
    +-----------------+     +-----------------+   +-----------------+    +-------------------+
             |
             v
   [ Google Gemini API ]
```

---

## 📁 Directory Structure

```
.github/
└── workflows/
    └── ci.yml                                        # GitHub Actions CI/CD Pipeline (Repository Root)
universal-audio-translation/
├── .env.example                                      # Environment variables template
├── .env                                              # Local environment configuration
├── .gitignore                                        # Git ignore configuration
├── Dockerfile                                        # Production Docker container build
├── pyproject.toml                                    # Standard Python packaging configuration
├── pytest.ini                                        # Pytest configuration
├── README.md                                         # Project documentation & manual testing guide
├── requirements.txt                                  # Python dependencies
├── generate_test_samples.py                          # Synthetic test audio generator
├── samples/                                          # Sample test audio files
│   ├── empty.wav                                     # 0-byte file for empty audio test
│   ├── unsupported.txt                               # Text file for unsupported media test
│   ├── english_sample.wav                            # Synthesized 16kHz PCM audio
│   └── telugu_sample.wav                             # Synthesized 16kHz PCM audio
├── app/
│   ├── __init__.py
│   ├── config.py                                     # Pydantic BaseSettings & env loader
│   ├── main.py                                       # FastAPI entrypoint & global handlers
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                                   # Dependency injection providers
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py                             # Master v1 router
│   │       └── endpoints/
│   │           ├── __init__.py
│   │           ├── audio.py                          # Translate & Transcribe endpoints
│   │           ├── capabilities.py                   # System capabilities
│   │           ├── health.py                         # Health check
│   │           └── models.py                         # Model registry
│   ├── core/
│   │   ├── __init__.py
│   │   └── exceptions.py                             # Domain exceptions
│   ├── interfaces/
│   │   ├── __init__.py
│   │   └── provider.py                               # BaseAudioProvider abstract interface
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── gemini_provider.py                        # Gemini via google-genai SDK
│   │   ├── whisper_provider.py                       # Whisper stub
│   │   ├── seamless_provider.py                      # SeamlessM4T stub
│   │   └── google_speech_provider.py                 # Google Cloud Speech stub
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── common.py                                 # StandardResponse envelope & metadata
│   │   ├── audio.py                                  # Audio transcription/translation schemas
│   │   ├── capabilities.py                           # Capabilities schemas
│   │   └── models.py                                 # Model discovery schemas
│   └── services/
│       ├── __init__.py
│       └── model_manager.py                          # Centralized ModelManager
└── tests/
    ├── __init__.py
    ├── conftest.py                                   # Pytest fixtures & audio generator
    ├── test_audio.py                                 # Mocked & unit integration test suite
    ├── test_capabilities.py                          # Capabilities endpoint tests
    ├── test_health.py                                # Health endpoint tests
    ├── test_live_gemini.py                           # Live Gemini API integration test
    └── test_models.py                                # Model registry tests
```

---

## 🚀 Setup & Installation

### 1. Prerequisites

- Python 3.11+
- Google Gemini API Key ([Get one at Google AI Studio](https://aistudio.google.com/))

### 2. Configure Virtual Environment

```powershell
cd "d:\voice to text api\universal-audio-translation"

# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Edit your `.env` file and insert your actual Google Gemini API key:

```ini
APP_NAME=universal-audio-translation
APP_ENV=development
DEBUG=True
PORT=8000
HOST=0.0.0.0

DEFAULT_AUDIO_PROVIDER=gemini
GEMINI_API_KEY=your_actual_gemini_api_key_here
GEMINI_MODEL=gemini-3.1-flash-lite
GEMINI_TIMEOUT_SECONDS=60
```

> [!NOTE]
> If `GEMINI_API_KEY` is not set or set to placeholder text, the API runs safely in unconfigured mode: metadata endpoints respond normally, and audio processing endpoints return clean HTTP 503 ProviderNotAvailable envelopes.

---

## 🧪 Running Automated Tests

Run the complete test suite:

```powershell
.\.venv\Scripts\pytest.exe -c pytest.ini tests -v
```

All 18 unit, integration, and mock tests run locally without requiring an active internet connection or API credits.
If a real `GEMINI_API_KEY` is set in `.env`, the 2 live tests in `tests/test_live_gemini.py` will automatically execute against Google's servers.

---

## 🔄 GitHub Actions CI/CD Pipeline

The project includes an enterprise-grade automated CI/CD pipeline configured at [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

### Trigger Conditions:
1. **Pull Requests:** Automatically executes for every pull request targeting the `main` branch.
2. **Branch Merges / Pushes:** Automatically executes every time a pull request is merged into the `main` branch (or direct push to `main`).
3. **Manual Trigger (`workflow_dispatch`):** Allows manual execution from the GitHub Actions dashboard.

### Pipeline Stages:
- **Stage 1 (`test`):**
  - Sets up Python 3.11 with pip caching.
  - Installs runtime and testing dependencies (`requirements.txt`, `pytest`, `pytest-cov`).
  - Executes full pytest suite with XML reporting and coverage analysis (`--cov=app`).
  - Uploads test and coverage reports as GitHub Actions artifacts (`test-results`).
- **Stage 2 (`build`):**
  - Depends on successful test completion (`needs: test`).
  - Builds standard Python wheel (`.whl`) and source distribution (`.tar.gz`) packages via `python -m build`.
  - Bundles a clean, production-ready application deployment archive (`universal-audio-translation-app.tar.gz`) excluding test files, virtual environments, and caches.
  - Verifies container buildability by building the Docker image (`docker build -t universal-audio-translation:${{ github.sha }} .`).
  - **Publishes the generated build artifacts** to GitHub Actions (`universal-audio-translation-build-${{ github.sha }}`) with a 30-day retention period.

### Configuring GitHub Secrets:
To enable live Gemini integration tests in GitHub Actions, navigate to:
**Repository Settings** $\rightarrow$ **Secrets and variables** $\rightarrow$ **Actions** $\rightarrow$ **New repository secret**:
- **Name:** `GEMINI_API_KEY`
- **Value:** `your_actual_gemini_api_key_here`

---

## 🖥️ Starting the API Server

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive Swagger documentation: `http://localhost:8000/docs`

---

## 💻 Manual Testing Commands (PowerShell)

### 1. Health Endpoint

Check API server status and active provider readiness:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/health" -Method Get | ConvertTo-Json -Depth 5
```

**Response when configured:**
```json
{
  "success": true,
  "data": {
    "status": "healthy",
    "active_provider": "gemini",
    "active_model": "gemini-2.5-flash",
    "active_provider_health": {
      "status": "healthy",
      "provider": "gemini",
      "model": "gemini-2.5-flash",
      "api_key_configured": true,
      "message": "Gemini ready for audio translation"
    },
    "registered_providers_count": 4
  },
  "error": null,
  "metadata": {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "processing_time_ms": 0.05
  }
}
```

---

### 2. Active Model Endpoint

Inspect the currently active AI provider parameters:

```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/models/active" -Method Get | ConvertTo-Json -Depth 5
```

---

### 3. English Audio Transcription

Transcribe English spoken audio verbatim:

```powershell
curl.exe -s -X POST "http://localhost:8000/api/v1/audio/transcribe" `
  -F "file=@samples\english_sample.wav;type=audio/wav" `
  -F "language=English"
```

Or via PowerShell 7+:
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/audio/transcribe" `
  -Method Post `
  -Form @{
    file = Get-Item "samples\english_sample.wav"
    language = "English"
  } | ConvertTo-Json -Depth 5
```

**Expected Response:**
```json
{
  "success": true,
  "data": {
    "text": "Hello, welcome to universal audio translation.",
    "detected_language": "English",
    "confidence": 1.0,
    "duration_seconds": null,
    "segments": null
  },
  "error": null,
  "metadata": {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "processing_time_ms": 750.40
  }
}
```

---

### 4. Telugu-to-English Audio Translation

Upload a Telugu audio recording and translate it into English:

```powershell
curl.exe -s -X POST "http://localhost:8000/api/v1/audio/translate" `
  -F "file=@samples\telugu_sample.wav;type=audio/wav" `
  -F "target_language=English" `
  -F "source_language=Telugu"
```

Or via PowerShell 7+:
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/api/v1/audio/translate" `
  -Method Post `
  -Form @{
    file = Get-Item "samples\telugu_sample.wav"
    target_language = "English"
    source_language = "Telugu"
  } | ConvertTo-Json -Depth 5
```

**Expected Response:**
```json
{
  "success": true,
  "data": {
    "translated_text": "Tomorrow there will be good rain for the crops.",
    "target_language": "English",
    "source_language": "Telugu",
    "original_text": "రేపు పంటలకు మంచి వర్షం కురుస్తుంది.",
    "confidence": 1.0,
    "duration_seconds": null
  },
  "error": null,
  "metadata": {
    "provider": "gemini",
    "model": "gemini-2.5-flash",
    "processing_time_ms": 920.15
  }
}
```

---

### 5. Unsupported Audio Format Validation

Test uploading an invalid media format (e.g., `.txt` file):

```powershell
curl.exe -s -X POST "http://localhost:8000/api/v1/audio/translate" `
  -F "file=@samples\unsupported.txt;type=text/plain" `
  -F "target_language=English"
```

**Response (HTTP 415):**
```json
{
  "success": false,
  "data": null,
  "error": "Unsupported audio media type 'text/plain'. Expected audio format such as wav, mp3, ogg, flac, m4a, or webm.",
  "metadata": {
    "timestamp": "2026-11-21T14:49:52.349279Z",
    "provider": null,
    "model": null,
    "processing_time_ms": null
  }
}
```

---

### 6. Empty Audio File Validation

Test uploading a 0-byte file:

```powershell
curl.exe -s -X POST "http://localhost:8000/api/v1/audio/transcribe" `
  -F "file=@samples\empty.wav;type=audio/wav"
```

**Response (HTTP 400):**
```json
{
  "success": false,
  "data": null,
  "error": "Uploaded audio file is empty.",
  "metadata": {
    "timestamp": "2026-11-21T14:49:46.832361Z",
    "provider": null,
    "model": null,
    "processing_time_ms": null
  }
}
```

---

## 🔒 Security Best Practices

1. **No Key Exposure:** API keys are never logged; error messages automatically sanitize and mask tokens (`key=***masked***`).
2. **Environment Isolation:** Keys are strictly retrieved from OS environment or `.env` file via `pydantic-settings`.
3. **Resource Leak Protection:** All uploaded `UploadFile` handles are explicitly closed via `finally` blocks, immediately freeing memory and removing underlying temporary spool files.

---

## 🔍 Diagnostic Notes: SSL Handshake Timeout Root Cause & Resolution

### Root Cause
In the `google-genai` SDK (`_api_client.py`), `types.HttpOptions(timeout=...)` is measured in **milliseconds**, not seconds:
```python
def get_timeout_in_seconds(timeout: Optional[Union[float, int]]) -> Optional[float]:
    if timeout:
        # HttpOptions.timeout is in milliseconds. But httpx.Client.request() expects seconds.
        timeout_in_seconds = timeout / 1000.0
```
When configured with `timeout=60`, the SDK calculated `timeout = 60 / 1000.0 = 0.06s` (60 milliseconds) and passed that as the socket timeout for TCP connection and TLS negotiation. Because a TLS 1.3 handshake across the internet requires ~80–200ms, the socket aborted prematurely with `_ssl.c:989: The handshake operation timed out`.

### Resolution
1. Passed `timeout_ms = float(self._timeout_seconds * 1000.0)` into `types.HttpOptions(timeout=...)`.
2. Updated the active model to `gemini-3.1-flash-lite` (since `gemini-2.5-flash` is deprecated by Google and returns 404, while `gemini-3.8-flash` experiences transient high demand).
3. Added diagnostic network checks (`diagnose_network_transport()`) in `app/providers/gemini_provider.py` and incorporated connection metrics into `/api/v1/health`.

---

## 🎙️ Stage 3: Real-Time Live Voice-to-English Translation

The platform features real-time, bidirectional live voice translation over WebSocket, supporting low-latency streaming of spoken audio (e.g. Telugu, Hindi, Tamil, Kannada, Marathi, Spanish) into English text for Web and Android clients.

### 1. Architecture Overview

```text
  [ Browser Client (Web Audio API) ]       [ Android App (Flutter / Dart) ]
                  |                                      |
                  |  16kHz Mono 16-bit PCM Audio Chunks  |
                  +------------------+-------------------+
                                     |
                                     v
                 [ FastAPI WebSocket: /api/v1/audio/live ]
                                     |
                                     v
                           [ LiveSessionManager ]
                                     |
                                     v
                           [ GeminiLiveProvider ]
                     (google-genai client.aio.live)
                                     |
                  Bi-Directional WebSocket (v1alpha)
                                     |
                                     v
               [ Google Gemini Live Model: gemini-3.5-live-translate-preview ]
                                     |
                      Streaming Real-Time Events
                     (Partial & Final English Text)
```

### 2. WebSocket Protocol (`/api/v1/audio/live`)

#### Step 1: Handshake
Client opens a WebSocket connection to `ws://localhost:8000/api/v1/audio/live` and sends an initial JSON configuration message:
```json
{
  "type": "start",
  "source_language": "auto",
  "target_language": "English"
}
```

#### Step 2: Session Confirmation
Server confirms session readiness:
```json
{
  "type": "session_started",
  "session_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
}
```

#### Step 3: Audio Streaming
Client streams raw binary PCM audio chunks:
- **Encoding**: Linear PCM, 16-bit signed integer little-endian
- **Sample Rate**: 16,000 Hz (16 kHz)
- **Channels**: 1 (Mono)
- **Chunk Cadence**: ~100 ms (~3,200 bytes per chunk)
- **MIME type**: `audio/pcm;rate=16000`

#### Step 4: Real-Time Translation Events
Server streams back JSON translation events:

**Partial In-Progress Translation:**
```json
{
  "type": "translation",
  "status": "partial",
  "source_language": "Telugu",
  "target_language": "English",
  "text": "Today I spent",
  "original_text": "ఈరోజు నేను"
}
```

**Finalized Segment:**
```json
{
  "type": "translation",
  "status": "final",
  "source_language": "Telugu",
  "target_language": "English",
  "text": "Today I spent two thousand rupees.",
  "original_text": "ఈరోజు నేను రెండు వేల రూపాయలు ఖర్చు చేశాను."
}
```

#### Step 5: Termination
Client can send `{"type": "stop"}` or close the WebSocket. The server cleans up resources and emits:
```json
{
  "type": "session_ended",
  "session_id": "...",
  "reason": "Client disconnected"
}
```

---

### 3. Client Applications

#### Web Browser Client (`clients/web/`)
- Located at [clients/web/index.html](file:///d:/voice%20to%20text%20api/universal-audio-translation/clients/web/index.html).
- Uses standard Web Audio API and `AudioContext` to record microphone audio, downsample to 16 kHz mono, and convert Float32 to 16-bit PCM.
- Accessible directly at `http://localhost:8000/client` when running the backend.

#### Android Client (`clients/android/`)
- Located at [clients/android/](file:///d:/voice%20to%20text%20api/universal-audio-translation/clients/android/).
- Built using **Flutter and Dart** with `record` and `web_socket_channel`.
- Pre-configured with microphone permissions in `AndroidManifest.xml`.
- Uses `ws://10.0.2.2:8000/api/v1/audio/live` for standard Android emulator loopback.

---

### 4. Configuration & Model Selection

| Environment Variable | Default Value | Description |
| :--- | :--- | :--- |
| `LIVE_PROVIDER` | `gemini` | Active live streaming AI provider |
| `GEMINI_LIVE_MODEL` | `gemini-3.5-live-translate-preview` | Model supporting `bidiGenerateContent` |
| `LIVE_AUDIO_SAMPLE_RATE` | `16000` | Sample rate in Hz (16 kHz) |
| `LIVE_AUDIO_CHANNELS` | `1` | Channels count (1 = mono) |
| `LIVE_AUDIO_CHUNK_DURATION_MS` | `100` | Target chunk duration in ms |
| `LIVE_MAX_SESSION_SECONDS` | `600` | Maximum session duration (10 min) |
| `MAX_AUDIO_CHUNK_SIZE_BYTES` | `65536` | Maximum single frame buffer limit (64 KB) |
| `MAX_CONCURRENT_LIVE_SESSIONS` | `20` | Server-wide concurrent live session cap |

> [!IMPORTANT]
> The Live API requires Gemini `v1alpha` WebSocket endpoints with models supporting the `bidiGenerateContent` method (such as `gemini-3.5-live-translate-preview`). File-based endpoints continue using `gemini-3.1-flash-lite`.

---

### 5. Troubleshooting & Considerations

- **Microphone Permissions**: Ensure browser or Android OS microphone permissions are allowed.
- **Audio Format**: Only 16-bit linear PCM at 16,000 Hz mono is accepted. Do not send compressed MP3/WAV headers in binary stream.
- **Pricing & Quotas**: Live bidirectional sessions consume Gemini tokens in real-time. Sessions automatically terminate after `LIVE_MAX_SESSION_SECONDS` to prevent runaway costs.
