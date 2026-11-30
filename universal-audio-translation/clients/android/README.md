# Universal Audio Translation - Android Client

Minimalist, real-time live voice-to-English translation Android client built using **Flutter and Dart**.

---

## 📱 Features

- **Real-Time Streaming**: Captures microphone audio as 16 kHz mono 16-bit PCM and continuously streams binary chunks to the FastAPI backend over WebSocket.
- **Partial & Final Updates**: Renders live in-progress translations as the user speaks, automatically rolling into a persistent list of finalized segments upon pauses.
- **Auto-Detection**: Supports Telugu, Hindi, Tamil, Kannada, Marathi, Spanish, and automatic language detection.
- **Zero API Key Exposure**: Connects strictly to your local or deployed FastAPI backend (`/api/v1/audio/live`); no Gemini credentials or secrets exist on the client.

---

## 🛠️ Prerequisites & Setup

### 1. Flutter SDK
If Flutter is not yet installed on your development machine:
1. Download Flutter SDK from [https://docs.flutter.dev/get-started/install/windows](https://docs.flutter.dev/get-started/install/windows).
2. Extract the archive and add `flutter\bin` to your `PATH` environment variable.
3. Verify installation:
   ```powershell
   flutter doctor
   ```

### 2. Android Studio & Emulator / Device
- Install Android Studio with Android SDK Command-line Tools and Android Emulator.
- Configure an Android Virtual Device (AVD) running Android 10+ (API 29+).

---

## 🚀 Running the Android App

1. Ensure your FastAPI backend is running:
   ```powershell
   cd universal-audio-translation
   .\.venv\Scripts\uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

2. Navigate to the Android client directory:
   ```bash
   cd clients/android
   ```

3. Fetch dependencies:
   ```bash
   flutter pub get
   ```

4. Launch the application on your emulator or connected device:
   ```bash
   flutter run
   ```

---

## 🌐 Network Configuration

| Target Device | Backend WebSocket URL |
| :--- | :--- |
| **Android Emulator** | `ws://10.0.2.2:8000/api/v1/audio/live` *(Default - aliases host loopback)* |
| **Physical Android Device** | `ws://<YOUR_COMPUTER_LAN_IP>:8000/api/v1/audio/live` *(e.g. `ws://192.168.1.50:8000/...`)* |

---

## 🔒 Permissions Configured

In `android/app/src/main/AndroidManifest.xml`:
- `android.permission.RECORD_AUDIO`: Microphone capture for PCM streaming.
- `android.permission.INTERNET`: WebSocket communication with backend.
- `android.permission.MODIFY_AUDIO_SETTINGS`: Low-latency audio buffer configuration.
