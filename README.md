# Universal Audio Translation API

A provider-independent audio transcription and translation system built using **Python, FastAPI, and Google Gemini AI**.

The project supports two primary audio-processing modes:

1. **Batch Audio Processing** – Upload a recorded audio file to transcribe or translate speech.
2. **Real-Time Audio Translation** – Stream microphone audio through a WebSocket connection and receive live English translations.

The system also provides browser and Android clients for real-time translation.

---

## 1. Project Features

- Audio file transcription.
- Audio file translation into English.
- Real-time microphone audio translation.
- Telugu and other language speech processing supported by the configured AI model.
- Gemini AI integration using the official Google GenAI SDK.
- Provider-independent architecture.
- REST API and WebSocket communication.
- Browser-based live translation interface.
- Flutter-based Android client.
- Audio upload validation and error handling.
- Configurable AI provider and model.
- Automated testing using Pytest.

---

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend programming |
| FastAPI | API development |
| Uvicorn | ASGI server |
| Pydantic | Data validation |
| Pydantic Settings | Application configuration |
| Google GenAI SDK | Gemini integration |
| Gemini Flash Lite | Batch audio processing |
| Gemini Live API | Real-time audio processing |
| WebSocket | Bidirectional live communication |
| HTML, CSS, JavaScript | Web client |
| Flutter and Dart | Android client |
| Pytest | Automated testing |

---

## 3. Project Architecture

```text
universal-audio-translation/
│
├── app/
│   ├── api/
│   ├── interfaces/
│   ├── providers/
│   ├── schemas/
│   ├── services/
│   └── main.py
│
├── clients/
│   ├── web/
│   └── android/
│
├── samples/
├── tests/
│
├── .env
├── .env.example
├── .gitignore
├── Dockerfile
├── generate_test_samples.py
├── pyproject.toml
├── pytest.ini
├── requirements.txt
└── README.md
```

The backend contains the API routes, provider interfaces, AI integrations, configuration and business logic.

The clients folder contains the browser and Android applications.

The tests folder contains automated tests.

---

## 4. Installation and Setup

### Prerequisites

- Python 3.11 or later.
- Google Gemini API key with access to the configured models.
- Git (optional).
- Flutter SDK for Android development.

### Step 1: Clone the project

```bash
git clone YOUR_REPOSITORY_URL
cd universal-audio-translation
```

Alternatively, open the existing project directory.

### Step 2: Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file using `.env.example` as a reference.

Example configuration:

```env
LIVE_PROVIDER=gemini

GEMINI_LIVE_MODEL=gemini-3.5-live-translate-preview

LIVE_AUDIO_SAMPLE_RATE=16000
LIVE_AUDIO_CHANNELS=1
LIVE_AUDIO_CHUNK_DURATION_MS=100

LIVE_MAX_SESSION_SECONDS=600
```

Add the Gemini API key using the exact variable name specified in your `.env.example`.

**Security:** Never commit `.env` or expose your API key in screenshots, logs or public repositories.

---

## 5. Start the Backend Server

Run:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The backend will be available at:

```text
http://localhost:8000
```

### Interactive API documentation

Open:

```text
http://localhost:8000/docs
```

FastAPI Swagger UI allows you to inspect and test the available REST endpoints.

---

# 6. REST API Endpoints

The project provides two primary REST endpoints for recorded audio.

## Endpoint 1: Audio Translation

**Method:** POST

**URL:**

```text
/api/v1/audio/translate
```

**Purpose:**

Accepts an audio file and returns its translation in the requested target language, configured according to the backend implementation.

### How to use it

1. Start the backend server.
2. Open `http://localhost:8000/docs`.
3. Expand `POST /api/v1/audio/translate`.
4. Click **Try it out**.
5. Select an audio file.
6. Fill in any additional required fields shown by Swagger.
7. Click **Execute**.
8. Inspect the JSON response.

### Example using cURL

The exact multipart field names and additional parameters should be taken from the Swagger request schema.

```bash
curl -X POST "http://localhost:8000/api/v1/audio/translate" \
  -F "audio=@samples/sample.wav"
```

Replace `audio` with the actual upload field name displayed in Swagger if it differs.

### Expected response structure

The API uses a common response envelope:

```json
{
  "success": true,
  "data": {
    "translated_text": "I need water."
  },
  "error": null,
  "metadata": {
    "provider": "gemini",
    "model": "configured-model",
    "processing_time_ms": 1200
  }
}
```

The example illustrates the response format; actual data fields depend on the endpoint schema.

---

## Endpoint 2: Audio Transcription

**Method:** POST

**URL:**

```text
/api/v1/audio/transcribe
```

**Purpose:**

Accepts a recorded audio file and converts the spoken content into text.

Unlike translation, transcription focuses on recognizing speech in its original language.

### How to use it

1. Open `http://localhost:8000/docs`.
2. Expand `POST /api/v1/audio/transcribe`.
3. Click **Try it out**.
4. Upload your audio file.
5. Fill in any required parameters.
6. Click **Execute**.
7. Check the transcription response.

### Example using cURL

```bash
curl -X POST "http://localhost:8000/api/v1/audio/transcribe" \
  -F "audio=@samples/sample.wav"
```

Use the actual multipart field name shown in Swagger if it differs.

### Expected response structure

```json
{
  "success": true,
  "data": {
    "text": "Recognized speech goes here.",
    "detected_language": "English"
  },
  "error": null,
  "metadata": {
    "provider": "gemini",
    "model": "configured-model",
    "processing_time_ms": 1200
  }
}
```

The example shows the intended structure; consult the actual Pydantic response schema for exact field names.

---

## 7. Difference Between Transcription and Translation

| Feature | Transcription | Translation |
|---|---|---|
| Endpoint | `/audio/transcribe` | `/audio/translate` |
| Input | Recorded audio | Recorded audio |
| Output | Recognized speech | Translated speech |
| Main purpose | Speech recognition | Language conversion |

Example:

**Original Telugu speech:**

```text
నాకు నీళ్లు కావాలి.
```

**Transcription:**

```text
నాకు నీళ్లు కావాలి.
```

**English translation:**

```text
I need water.
```

---

# 8. Real-Time Audio Translation

The project also provides live audio translation using the Gemini Live API.

**Protocol:** WebSocket

**Endpoint:**

```text
/api/v1/audio/live
```

Unlike REST endpoints, WebSocket maintains a persistent connection between the client and backend.

### How it works

1. The user opens the browser application.
2. The browser requests microphone permission.
3. Audio is captured continuously.
4. Audio is converted into the configured PCM format.
5. Audio chunks are sent through WebSocket.
6. FastAPI forwards the audio to Gemini Live.
7. Translation events are returned to the client.
8. The browser displays live and completed translations.

### Audio configuration

| Parameter | Value |
|---|---|
| Sample rate | 16,000 Hz |
| Channels | Mono |
| Bit depth | 16-bit |
| Chunk duration | 100 ms |
| Audio format | PCM |

### Browser client

Open:

```text
http://localhost:8000/client
```

Steps:

1. Allow microphone permission.
2. Select the source language if the interface provides that option.
3. Click Start Recording.
4. Speak into the microphone.
5. Observe the Live Preview.
6. Wait for completed translations.
7. Click Stop Recording to finalize the session.

### Live translation sections

**Live Preview**

Displays the translation while speech is being processed.

**Final Translations**

Displays completed translation results.

The implementation accumulates streaming text, handles partial and final events, and attempts to preserve pending output when recording stops.

### Stop Recording

The client sends a stop message to the backend.

The backend signals the end of the audio stream, processes pending events and sends the session-ending event before the connection closes.

---

# 9. Android Application

The project includes a Flutter-based Android client.

### Main technologies

- Flutter
- Dart
- record
- web_socket_channel

### Android emulator WebSocket address

```text
ws://10.0.2.2:8000/api/v1/audio/live
```

The address `10.0.2.2` allows an Android emulator to connect to the host computer's localhost.

### Run the Android application

```powershell
cd clients/android
flutter pub get
flutter run
```

For a physical Android phone, configure the WebSocket URL using your computer's local network IP address. Ensure both devices are connected to the same network and the firewall allows the connection.

---

# 10. Provider Abstraction Architecture

The project uses a provider-independent architecture.

The purpose is to avoid tightly coupling the API routes to a single AI provider.

The common audio provider interface defines methods such as:

- `transcribe()`
- `translate()`
- `get_capabilities()`
- `check_health()`
- `is_available()`

The Gemini provider implements the common interface.

Additional provider implementations are represented by provider stubs and can be developed in the future.

### ModelManager

ModelManager selects the configured provider.

This makes it possible to extend the application with additional providers without rewriting the API endpoints.

Note that provider availability and full implementation depend on the individual provider integration.

---

# 11. Additional System Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/models` | Lists configured models |
| GET | `/api/v1/models/active` | Returns active model information |
| GET | `/api/v1/capabilities` | Returns provider capabilities |
| GET | `/api/v1/health` | Checks application health |

---

# 12. Error Handling and Validation

The backend includes safeguards for uploaded audio:

- Audio file format validation.
- Maximum upload size of 25 MB.
- Uploaded file cleanup.
- File closing in `finally` blocks.
- Sanitized error messages.
- Timeout handling.
- Provider availability checks.

These controls help improve reliability and prevent invalid uploads from disrupting the application.

---

# 13. Running Automated Tests

The project uses Pytest.

Run the complete test suite:

```powershell
pytest tests -v
```

The latest development report recorded:

```text
32 passed in 11.53s
```

The tests cover:

- Audio endpoints.
- Model registry.
- Capabilities.
- Health checks.
- Live translation logic.
- Partial and final event handling.
- Duplicate translation handling.
- WebSocket stop and flush behavior.

This is a previously reported development result, not a guarantee that the current checkout will produce the same result.

---

# 14. Project Security

- Keep API keys inside `.env`.
- Do not commit `.env` to GitHub.
- Use `.env.example` for public configuration documentation.
- Validate uploaded audio.
- Avoid exposing credentials in application logs.
- Use secure WebSocket connections (`wss://`) in production.
- Apply authentication, rate limiting and deployment security before exposing the service publicly.

---

# 15. Future Enhancements

- Add more speech and translation providers.
- Improve multilingual support.
- Add automatic language detection.
- Add translation history and export.
- Add authentication and user management.
- Add improved streaming recovery and reconnection.
- Add deployment and production monitoring.
- Add transaction and structured information extraction as a separate feature.

---

# 16. Conclusion

Universal Audio Translation API provides a unified architecture for recorded audio transcription, recorded audio translation and real-time audio translation.

By combining FastAPI, provider abstraction, Gemini AI, WebSockets, a browser client and a Flutter Android application, the system provides a foundation for extensible multilingual audio applications.

**Project:** Universal Audio Translation API  
**Backend:** Python + FastAPI  
**AI Integration:** Google Gemini  
**Live Communication:** WebSocket  
**Clients:** Web and Android
