
from pathlib import Path
from app.services.stt.wenet_service import WeNetSTT

service = WeNetSTT()

audio_path = Path("tests/sample.wav")

features = service.compute_feature(str(audio_path))

print("Feature extraction successful")
print("Feature shape:", features.shape)
print("Feature dtype:", features.dtype)
