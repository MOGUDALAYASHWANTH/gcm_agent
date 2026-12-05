
from pathlib import Path
import threading

from faster_whisper import WhisperModel
import time


class WhisperSTT:
    """Local Whisper transcription using CPU and INT8."""

    def __init__(self):
        self.model = None
        self.model_lock = threading.Lock()

    def load_model(self):
        if self.model is not None:
            return self.model

        with self.model_lock:
            if self.model is None:
                print("Loading Whisper large-v3-turbo...")

                # self.model = WhisperModel(
                #     "large-v3-turbo",
                #     device="cpu",
                #     compute_type="int8",
                # )
                self.model = WhisperModel(
                    "small.en",
                    device="cpu",
                    compute_type="int8",
                    cpu_threads=8,
                    num_workers=1,
                )

                print("Whisper model loaded successfully.")

        return self.model

    def transcribe(self, audio_path: str) -> str:
        start = time.perf_counter()
        model = self.load_model()
        model_loaded = time.perf_counter()

        # segments, info = model.transcribe(
        #     audio_path,
        #     language="en",
        #     beam_size=5,
        #     # initial_prompt=(
        #     #     "Names and technical terms: "
        #     #     "Yashwanth, GCM TechSolutions, "
        #     #     "Python Developer, FastAPI."
        #     # ),
        #     vad_filter=True,
        # )
        segments, info = model.transcribe(
            audio_path,
            language="en",
            beam_size=1,
            initial_prompt=(
                "Names and technical terms: "
                "Bizworldusa.com,Yashwanth,Triveni, GCM TechSolutions, "
                "Python Developer, FastAPI."
            ),
            vad_filter=True,
            condition_on_previous_text=False,
        )

        transcript = " ".join(
            segment.text.strip()
            for segment in segments
        )
        finished = time.perf_counter()

        print(f"Whisper model access: {model_loaded - start:.2f}s")
        print(f"Whisper transcription: {finished - model_loaded:.2f}s")
        print(f"Total Whisper time: {finished - start:.2f}s")


        return transcript.strip()
