
from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

# from app.services.stt.wenet_service import WeNetSTT

router = APIRouter(prefix="/stt", tags=["Speech-to-Text"])

# stt_service = WeNetSTT(device="cpu")
# from app.services.stt.sherpa_service import SherpaSTT

# stt_service = SherpaSTT()

from app.services.stt.sherpa_service import SherpaSTT
from app.services.stt.whisper_service import WhisperSTT

stt_service = SherpaSTT()
whisper_service = WhisperSTT()

MAX_FILE_SIZE = 25 * 1024 * 1024


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension != ".wav":
        raise HTTPException(
            status_code=400,
            detail="Currently only WAV audio files are supported."
        )

    audio_data = await file.read(MAX_FILE_SIZE + 1)

    if not audio_data:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty."
        )

    if len(audio_data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum audio file size is 25 MB."
        )

    temp_path = None

    try:
        with NamedTemporaryFile(
            delete=False,
            suffix=".wav"
        ) as temp:
            temp.write(audio_data)
            temp_path = temp.name

        text = await run_in_threadpool(
            stt_service.transcribe,
            temp_path
        )

        return {
            "success": True,
            "text": text,
            "language": "en"
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {exc}"
        )

    finally:
        if temp_path:
            Path(temp_path).unlink(missing_ok=True)
