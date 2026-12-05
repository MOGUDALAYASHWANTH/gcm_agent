class PCM16Resampler extends AudioWorkletProcessor {
    constructor(options) {
        super();

        this.targetRate = options.processorOptions?.targetRate || 16000;
        this.inputRate = sampleRate;
        this.ratio = this.inputRate / this.targetRate;

        // 63-tap low-pass FIR filter to prevent aliasing.
        this.taps = 63;
        this.half = Math.floor(this.taps / 2);
        this.coefficients = this.createFilter();

        this.samples = [];
        this.nextPosition = this.half;
        this.outputChunk = [];
        this.chunkSize = 1600; // 100 ms at 16 kHz
        this.stopping = false;
        this.stopped = false;

        this.port.onmessage = (event) => {
            if (event.data?.type === "stop" && !this.stopping) {
                this.stopping = true;
                this.flush();
            }
        };
    }

    createFilter() {
        const cutoff = 0.45 * this.targetRate / this.inputRate;
        const coefficients = [];

        for (let i = 0; i < this.taps; i++) {
            const n = i - this.half;
            const x = 2 * cutoff * n;
            const sinc = x === 0
                ? 1
                : Math.sin(Math.PI * x) / (Math.PI * x);

            const window =
                0.5 - 0.5 * Math.cos(
                    (2 * Math.PI * i) / (this.taps - 1)
                );

            coefficients.push(2 * cutoff * sinc * window);
        }

        const sum = coefficients.reduce((a, b) => a + b, 0);
        return coefficients.map(value => value / sum);
    }

    appendSamples(input) {
        for (let i = 0; i < input.length; i++) {
            this.samples.push(input[i]);
        }
    }

    emitSample(value) {
        const clipped = Math.max(-1, Math.min(1, value));
        const pcm = clipped < 0
            ? Math.round(clipped * 32768)
            : Math.round(clipped * 32767);

        this.outputChunk.push(pcm);

        if (this.outputChunk.length >= this.chunkSize) {
            this.sendChunk();
        }
    }

    sendChunk() {
        if (this.outputChunk.length === 0) return;

        const chunk = new Int16Array(this.outputChunk);
        this.port.postMessage(
            { type: "audio", buffer: chunk.buffer },
            [chunk.buffer]
        );

        this.outputChunk = [];
    }

    produceSamples() {
        while (
            this.nextPosition + this.half <
            this.samples.length
        ) {
            const center = Math.floor(this.nextPosition);
            let value = 0;

            for (let i = 0; i < this.taps; i++) {
                const index = center + i - this.half;
                value += this.samples[index] * this.coefficients[i];
            }

            this.emitSample(value);
            this.nextPosition += this.ratio;
        }

        // Retain only the samples needed for the next filter window.
        const removeCount = Math.max(
            0,
            Math.floor(this.nextPosition) - this.half
        );

        if (removeCount > 0) {
            this.samples.splice(0, removeCount);
            this.nextPosition -= removeCount;
        }
    }

    flush() {
        // Pad the filter's trailing window so its remaining output is emitted.
        for (let i = 0; i < this.half + 2; i++) {
            this.samples.push(0);
        }

        this.produceSamples();
        this.sendChunk();

        this.stopped = true;
        this.port.postMessage({ type: "stopped" });
    }

    process(inputs, outputs) {
        // Keep the output silent; this node is only an audio processor.
        for (const output of outputs) {
            for (const channel of output) {
                channel.fill(0);
            }
        }

        if (this.stopping || this.stopped) {
            return !this.stopped;
        }

        const input = inputs[0];
        if (!input || input.length === 0) return true;

        // Downmix all input channels to mono.
        const channelCount = input.length;
        const frameCount = input[0].length;
        const mono = new Float32Array(frameCount);

        for (let channel = 0; channel < channelCount; channel++) {
            for (let i = 0; i < frameCount; i++) {
                mono[i] += input[channel][i] / channelCount;
            }
        }

        this.appendSamples(mono);
        this.produceSamples();

        return true;
    }
}

registerProcessor("pcm16-resampler", PCM16Resampler);