/**
 * Live Audio Translation Web Client Application Logic.
 *
 * Implements clean separation of in-progress Live Preview and Final Translations,
 * deduplication of overlapping sentence events, and safe end-of-audio flushing on stop.
 */

let websocket = null;
let pcmRecorder = null;
let activeSessionId = null;
let isStopping = false;
let stopSafetyTimer = null;
let lastFinalText = "";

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
    btnStop.disabled = true;
    isStopping = false;
    lastFinalText = "";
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
            cleanupWebSocket();
        };

        websocket.onclose = (event) => {
            console.log("WebSocket closed:", event.code, event.reason);
            cleanupWebSocket();
        };

    } catch (err) {
        showError(`Failed to connect: ${err.message}`);
        cleanupWebSocket();
    }
}

async function handleServerEvent(event) {
    switch (event.type) {
        case "session_started":
            activeSessionId = event.session_id;
            console.log("Session started successfully:", activeSessionId);
            updateWsStatus(true, `Active (Session: ${activeSessionId.slice(0, 8)}...)`);
            btnStop.disabled = false;
            lastFinalText = "";

            // Step 2: Initialize microphone capture and stream audio chunks
            try {
                pcmRecorder = new PcmRecorder({
                    targetSampleRate: 16000,
                    onAudioChunk: (pcmArrayBuffer) => {
                        if (websocket && websocket.readyState === WebSocket.OPEN && !isStopping) {
                            websocket.send(pcmArrayBuffer);
                        }
                    },
                });
                await pcmRecorder.start();
                updateMicStatus(true, "Listening & Streaming PCM...");
                partialText.textContent = "Listening... start speaking now.";
            } catch (micErr) {
                showError(`Microphone access error: ${micErr.message}. Check permissions.`);
                cleanupWebSocket();
            }
            break;

        case "translation":
            if (event.status === "partial") {
                // Requirement 2, 3, 4: Display partial results ONLY in Live Preview section
                if (event.text && event.text.trim()) {
                    partialText.textContent = event.text.trim();
                }
            } else if (event.status === "final") {
                // Requirement 6, 7, 8: Completed translation received
                handleFinalTranslation(event);
            }
            break;

        case "error":
            showError(`Server error: ${event.message} (${event.code || "LIVE_ERROR"})`);
            break;

        case "session_ended":
            console.log("Session ended cleanly by server:", event.reason);
            cleanupWebSocket();
            break;

        default:
            console.log("Unknown server event:", event);
    }
}

function handleFinalTranslation(event) {
    const cleanText = event.text ? event.text.trim() : "";
    if (!cleanText) return;

    // Requirement 7: Deduplication and overlap handling
    const firstItem = historyList.firstElementChild;
    if (firstItem) {
        const lastTextEl = firstItem.querySelector(".history-text");
        const lastText = lastTextEl ? lastTextEl.textContent.trim() : "";

        // 1. Exact duplicate sentence
        if (cleanText === lastText) {
            return;
        }

        // 2. Incoming text is an expanded/completed version of the previous incomplete prefix
        if (cleanText.toLowerCase().startsWith(lastText.toLowerCase()) && cleanText.length > lastText.length) {
            lastTextEl.textContent = cleanText;
            if (event.original_text) {
                const origEl = firstItem.querySelector(".history-original");
                if (origEl) {
                    origEl.textContent = `Spoken: "${escapeHtml(event.original_text)}"`;
                }
            }
            lastFinalText = cleanText;
            partialText.textContent = isStopping ? "" : "Listening...";
            return;
        }

        // 3. Incoming text is a shorter prefix/subset of an already finalized sentence
        if (lastText.toLowerCase().startsWith(cleanText.toLowerCase())) {
            return;
        }
    }

    // Append new completed sentence
    appendHistoryItem(event);
    lastFinalText = cleanText;

    // Reset Live Preview for next sentence
    partialText.textContent = isStopping ? "" : "Listening...";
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
    lastFinalText = "";
}

/**
 * Requirement 9: Stop recording safely, flush remaining audio, and wait for pending final events.
 */
async function stopStreaming() {
    if (isStopping) return;
    isStopping = true;

    btnStart.disabled = true;
    btnStop.disabled = true;

    // 1. Stop microphone immediately to prevent any new audio from being captured
    if (pcmRecorder) {
        pcmRecorder.stop();
        pcmRecorder = null;
    }
    updateMicStatus(false, "Microphone Stopped");
    updateWsStatus(true, "Finalizing remaining translation...");

    // 2. Send stop control message to backend to flush remaining audio
    if (websocket && websocket.readyState === WebSocket.OPEN) {
        try {
            websocket.send(JSON.stringify({ type: "stop" }));
        } catch (e) {
            console.error("Error sending stop signal:", e);
        }

        // 3. Wait for pending final translation events before closing WebSocket (4s timeout)
        stopSafetyTimer = setTimeout(() => {
            console.log("Stop safety timeout reached, closing WebSocket.");
            cleanupWebSocket();
        }, 4000);
    } else {
        cleanupWebSocket();
    }
}

function cleanupWebSocket() {
    if (stopSafetyTimer) {
        clearTimeout(stopSafetyTimer);
        stopSafetyTimer = null;
    }

    if (pcmRecorder) {
        pcmRecorder.stop();
        pcmRecorder = null;
    }

    if (websocket) {
        try {
            websocket.close();
        } catch (e) {}
        websocket = null;
    }

    isStopping = false;
    btnStart.disabled = false;
    btnStop.disabled = true;
    updateWsStatus(false, "Disconnected");
    updateMicStatus(false, "Microphone Idle");
    activeSessionId = null;
}

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}
