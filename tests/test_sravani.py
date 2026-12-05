
import soundfile as sf
import numpy as np
import torch

from transformers import AutoModel

MODEL_ID = "ARTPARK-IISc/SraVaani-0.5-live"

print("Loading SraVaani on CPU...")

model = AutoModel.from_pretrained(
    MODEL_ID,
    trust_remote_code=True,
).to("cpu").eval()

print("Model loaded.")

audio, sample_rate = sf.read(
    "tests/4.wav",
    dtype="float32",
)

if audio.ndim == 2:
    audio = audio.mean(axis=1)

if sample_rate != 16000:
    raise ValueError(
        f"Expected 16000 Hz audio, got {sample_rate} Hz. "
        "Resample before running this test."
    )

print("Running offline transcription...")

with torch.inference_mode():
    result = model.transcribe(["tests/4.wav"])

print("\nSRAVAANI TRANSCRIPT:")
print(result[0])

print("\nTesting streaming API...")

stream = model.new_stream()

with torch.inference_mode():
    # Simulate microphone input in 100 ms blocks.
    block_size = 1600

    for start in range(0, len(audio), block_size):
        block = audio[start:start + block_size]
        partial = model.stream_audio(stream, block)

    final_text = model.finalize(stream)

print("\nSTREAMING FINAL TRANSCRIPT:")
print(final_text)
