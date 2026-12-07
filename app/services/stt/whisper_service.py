
import os
import threading
import time

from faster_whisper import WhisperModel


class WhisperSTT:
    def __init__(self):
        self.model = None

        self.model_lock = threading.Lock()
        self.inference_lock = threading.Lock()

        self.cpu_threads = int(
            os.getenv("WHISPER_CPU_THREADS", "4")
        )

    def load_model(self):
        if self.model is not None:
            return self.model

        with self.model_lock:
            if self.model is None:
                print("Loading Whisper small.en...")

                self.model = WhisperModel(
                    "small.en",
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=self.cpu_threads,
                    num_workers=1,
                )

                print("Whisper small.en loaded.")

        return self.model

    def transcribe(self, audio_path: str) -> dict:
        model = self.load_model()

        start = time.perf_counter()

        # Avoid multiple simultaneous CPU inference jobs.
        with self.inference_lock:
            segments, info = model.transcribe(
                audio_path,
                language="en",
                beam_size=1,
                initial_prompt=(
                    "Yashwanth, Triveni,GCM TechSolutions, "
                    "Python Developer, FastAPI,"
                "Bizworldusa,franchise,"),
                vad_filter=True,
                condition_on_previous_text=False,
            )

            # Transcription happens while consuming this generator.
            transcript = " ".join(
                segment.text.strip()
                for segment in segments
            ).strip()

        elapsed = time.perf_counter() - start

        return {
            "text": transcript,
            "language": info.language,
            "audio_duration": round(info.duration, 2),
            "processing_time": round(elapsed, 2),
        }


whisper_service = WhisperSTT()
