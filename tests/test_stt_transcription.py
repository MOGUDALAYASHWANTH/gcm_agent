
from app.services.stt.wenet_service import WeNetSTT

service = WeNetSTT(device="cpu")

audio_path = "tests/3.wav"

print("Loading model and transcribing audio...")

text = service.transcribe(audio_path)

print("\n========== TRANSCRIPTION ==========")
print(text)
print("===================================")
