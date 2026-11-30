/**
 * PCM Audio Recorder and Resampler.
 * Captures microphone audio via Web Audio API, resamples to 16,000 Hz mono,
 * and converts to 16-bit signed little-endian PCM binary chunks.
 */

class PcmRecorder {
    constructor(options = {}) {
        this.targetSampleRate = options.targetSampleRate || 16000;
        this.onAudioChunk = options.onAudioChunk || (() => {});
        this.audioContext = null;
        this.mediaStream = null;
        this.processor = null;
        this.source = null;
        this.isRecording = false;
    }

    async start() {
        if (this.isRecording) return;

        // Request microphone access
        this.mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                channelCount: 1,
                sampleRate: this.targetSampleRate,
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true,
            },
        });

        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        this.audioContext = new AudioCtx();
        const inputSampleRate = this.audioContext.sampleRate;

        this.source = this.audioContext.createMediaStreamSource(this.mediaStream);

        // 4096 buffer size provides smooth chunks (~85ms at 48kHz, ~250ms at 16kHz)
        const bufferSize = 4096;
        this.processor = this.audioContext.createScriptProcessor(bufferSize, 1, 1);

        this.processor.onaudioprocess = (e) => {
            if (!this.isRecording) return;
            const inputChannelData = e.inputBuffer.getChannelData(0);

            // Resample down to 16,000 Hz if necessary
            const resampledData = this._resample(inputChannelData, inputSampleRate, this.targetSampleRate);

            // Convert Float32 samples [-1.0, 1.0] to 16-bit signed PCM
            const pcmBuffer = this._floatTo16BitPCM(resampledData);

            if (pcmBuffer.byteLength > 0) {
                this.onAudioChunk(pcmBuffer);
            }
        };

        this.source.connect(this.processor);
        this.processor.connect(this.audioContext.destination);
        this.isRecording = true;
    }

    stop() {
        if (!this.isRecording) return;
        this.isRecording = false;

        if (this.processor) {
            this.processor.disconnect();
            this.processor = null;
        }

        if (this.source) {
            this.source.disconnect();
            this.source = null;
        }

        if (this.mediaStream) {
            this.mediaStream.getTracks().forEach((track) => track.stop());
            this.mediaStream = null;
        }

        if (this.audioContext && this.audioContext.state !== "closed") {
            this.audioContext.close();
            this.audioContext = null;
        }
    }

    _resample(sourceBuffer, sourceSampleRate, targetSampleRate) {
        if (sourceSampleRate === targetSampleRate) {
            return sourceBuffer;
        }
        const ratio = sourceSampleRate / targetSampleRate;
        const newLength = Math.round(sourceBuffer.length / ratio);
        const result = new Float32Array(newLength);
        let offsetResult = 0;
        let offsetSource = 0;

        while (offsetResult < result.length) {
            const nextOffsetSource = Math.round((offsetResult + 1) * ratio);
            let accum = 0;
            let count = 0;
            for (let i = offsetSource; i < nextOffsetSource && i < sourceBuffer.length; i++) {
                accum += sourceBuffer[i];
                count++;
            }
            result[offsetResult] = count > 0 ? accum / count : 0;
            offsetResult++;
            offsetSource = nextOffsetSource;
        }
        return result;
    }

    _floatTo16BitPCM(input) {
        const output = new Int16Array(input.length);
        for (let i = 0; i < input.length; i++) {
            const s = Math.max(-1, Math.min(1, input[i]));
            output[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
        }
        return output.buffer;
    }
}
