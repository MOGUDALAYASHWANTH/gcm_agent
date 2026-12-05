
import asyncio
import json
import sys

import numpy as np
import soundfile as sf
import torch
import torchaudio
import websockets


async def main(audio_path):
    audio, sample_rate = sf.read(
        audio_path,
        dtype="float32",
        always_2d=True,
    )

    # Convert stereo to mono.
    audio = audio.mean(axis=1)

    waveform = torch.from_numpy(audio)

    if sample_rate != 16000:
        waveform = torchaudio.functional.resample(
            waveform,
            orig_freq=sample_rate,
            new_freq=16000,
        )

    audio = waveform.numpy()

    # Convert float audio to signed 16-bit PCM.
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767).astype("<i2")

    uri = "ws://127.0.0.1:8000/api/v1/stt/stream"

    async with websockets.connect(uri, max_size=None) as ws:
        print("Connected.")

        ready = json.loads(await ws.recv())
        print("Server:", ready)

        # Send 200 ms audio chunks.
        chunk_size = 3200

        for start in range(0, len(pcm), chunk_size):
            chunk = pcm[start:start + chunk_size]
            await ws.send(chunk.tobytes())

        await ws.send(json.dumps({"type": "end"}))

        while True:
            response = json.loads(await ws.recv())

            print("\nReceived:", response)

            if response["type"] == "final":
                print("\nFINAL TRANSCRIPT:")
                print(response["text"])
                break

            if response["type"] == "error":
                print("ERROR:", response["message"])
                break


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python tests/test_stt_streaming.py path_to_audio.wav")
        sys.exit(1)

    asyncio.run(main(sys.argv[1]))
