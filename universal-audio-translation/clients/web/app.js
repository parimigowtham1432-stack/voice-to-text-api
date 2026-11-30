/**
 * Live Audio Translation Web Client Application Logic.
 */

let websocket = null;
let pcmRecorder = null;
let activeSessionId = null;

const serverUrlInput = document.getElementById("serverUrl");
const sourceLangSelect = document.getElementById("sourceLang");
const btnStart = document.getElementById("btnStart");
const btnStop = document.getElementById("btnStop");
const wsDot = document.getElementById("wsDot");
const wsStatus = document.getElementById("wsStatus");
const micDot = document.getElementById("micDot");
const micStatus = document.getElementById("micStatus");
const partialText = document.getElementById("partialText");
const historyList = document.getElementById("historyList");
const errorBanner = document.getElementById("errorBanner");

function showError(msg) {
    if (!msg) {
        errorBanner.style.display = "none";
        errorBanner.textContent = "";
        return;
    }
    errorBanner.style.display = "block";
    errorBanner.textContent = msg;
}

function updateWsStatus(connected, text) {
    wsDot.className = "dot" + (connected ? " connected" : "");
    wsStatus.textContent = text;
}

function updateMicStatus(recording, text) {
    micDot.className = "dot" + (recording ? " recording" : "");
    micStatus.textContent = text;
}

async function startStreaming() {
    showError(null);
    const wsUrl = serverUrlInput.value.trim();
    const sourceLanguage = sourceLangSelect.value;

    btnStart.disabled = true;
    updateWsStatus(false, "Connecting to backend...");

    try {
        websocket = new WebSocket(wsUrl);
        websocket.binaryType = "arraybuffer";

        websocket.onopen = async () => {
            updateWsStatus(true, "WebSocket Connected");
            // Step 1: Send initial handshake control message
            const startPayload = {
                type: "start",
                source_language: sourceLanguage,
                target_language: "English",
            };
            websocket.send(JSON.stringify(startPayload));
        };

        websocket.onmessage = async (event) => {
            try {
                const data = JSON.parse(event.data);
                handleServerEvent(data);
            } catch (err) {
                console.error("Failed to parse server message:", err, event.data);
            }
        };

        websocket.onerror = (err) => {
            console.error("WebSocket error:", err);
            showError("WebSocket connection failure. Ensure FastAPI backend is running.");
            stopStreaming();
        };

        websocket.onclose = (event) => {
            console.log("WebSocket closed:", event.code, event.reason);
            updateWsStatus(false, "Disconnected");
            stopStreaming();
        };

    } catch (err) {
        showError(`Failed to connect: ${err.message}`);
        btnStart.disabled = false;
        btnStop.disabled = true;
    }
}

async function handleServerEvent(event) {
    switch (event.type) {
        case "session_started":
            activeSessionId = event.session_id;
            console.log("Session started successfully:", activeSessionId);
            updateWsStatus(true, `Active (Session: ${activeSessionId.slice(0, 8)}...)`);
            btnStop.disabled = false;

            // Step 2: Initialize microphone capture and stream audio chunks
            try {
                pcmRecorder = new PcmRecorder({
                    targetSampleRate: 16000,
                    onAudioChunk: (pcmArrayBuffer) => {
                        if (websocket && websocket.readyState === WebSocket.OPEN) {
                            websocket.send(pcmArrayBuffer);
                        }
                    },
                });
                await pcmRecorder.start();
                updateMicStatus(true, "Listening & Streaming PCM...");
                partialText.textContent = "Listening... start speaking now.";
            } catch (micErr) {
                showError(`Microphone access error: ${micErr.message}. Check permissions.`);
                stopStreaming();
            }
            break;

        case "translation":
            if (event.status === "partial") {
                // Live partial update
                partialText.textContent = event.text;
            } else if (event.status === "final") {
                // Finalized translation segment
                partialText.textContent = "";
                appendHistoryItem(event);
            }
            break;

        case "error":
            showError(`Server error: ${event.message} (${event.code || "LIVE_ERROR"})`);
            break;

        case "session_ended":
            console.log("Session ended by server:", event.reason);
            stopStreaming();
            break;

        default:
            console.log("Unknown server event:", event);
    }
}

function appendHistoryItem(event) {
    const item = document.createElement("div");
    item.className = "history-item";

    const timeStr = new Date().toLocaleTimeString();
    const sourceBadge = event.source_language ? `From ${event.source_language}` : "Voice";

    let originalHtml = "";
    if (event.original_text) {
        originalHtml = `<div class="history-original">Spoken: "${escapeHtml(event.original_text)}"</div>`;
    }

    item.innerHTML = `
        <div class="history-header">
            <span>${sourceBadge} ➔ ${event.target_language}</span>
            <span>${timeStr}</span>
        </div>
        <div class="history-text">${escapeHtml(event.text)}</div>
        ${originalHtml}
    `;

    historyList.prepend(item);
}

function clearHistory() {
    historyList.innerHTML = "";
}

function stopStreaming() {
    btnStart.disabled = false;
    btnStop.disabled = true;

    // Stop microphone
    if (pcmRecorder) {
        pcmRecorder.stop();
        pcmRecorder = null;
    }
    updateMicStatus(false, "Microphone Idle");

    // Close WebSocket cleanly
    if (websocket) {
        if (websocket.readyState === WebSocket.OPEN) {
            try {
                websocket.send(JSON.stringify({ type: "stop" }));
            } catch (e) {}
            websocket.close();
        }
        websocket = null;
    }
    updateWsStatus(false, "Disconnected");
    activeSessionId = null;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
