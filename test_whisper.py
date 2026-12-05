
from app.services.stt.whisper_service import WhisperSTT

stt = WhisperSTT()

audio_file = "tests/4.wav"

print("Starting Whisper transcription...")

result = stt.transcribe(audio_file)

print("\nWHISPER TRANSCRIPT:")
print(result)
