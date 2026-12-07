
from pathlib import Path
from tempfile import NamedTemporaryFile
import time

from fastapi import APIRouter, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool

from app.services.stt.whisper_service import whisper_service


router = APIRouter(
    prefix="/stt",
    tags=["Speech Recognition"]
)

MAX_FILE_SIZE = 25 * 1024 * 1024

ALLOWED_AUDIO_TYPES = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mpeg": ".mp3",
    "audio/mp4": ".mp4",
    "audio/mp3": ".mp3",
}


@router.post("/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...)
):
    content_type = (
        file.content_type or ""
    ).split(";")[0].lower()

    suffix = ALLOWED_AUDIO_TYPES.get(content_type)

    if not suffix:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported audio type: {content_type}"
        )

    audio_data = await file.read()

    if not audio_data:
        raise HTTPException(
            status_code=400,
            detail="Audio file is empty."
        )

    if len(audio_data) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Audio file exceeds 25 MB."
        )

    temp_path = None

    try:
        with NamedTemporaryFile(
            suffix=suffix,
            delete=False
        ) as temp:
            temp.write(audio_data)
            temp_path = temp.name

        result = await run_in_threadpool(
            whisper_service.transcribe,
            temp_path
        )

        if not result["text"]:
            raise HTTPException(
                status_code=422,
                detail="No speech could be recognized."
            )

        return {
            "success": True,
            "model": "small.en",
            **result
        }

    except HTTPException:
        raise

    except Exception:
        import logging
        logging.exception("Audio transcription failed")

        raise HTTPException(
            status_code=500,
            detail="Speech transcription failed."
        )

    finally:
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()
