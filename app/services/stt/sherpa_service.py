
from importlib.metadata import files
from pathlib import Path
import threading

import numpy as np
import soundfile as sf
import sherpa_onnx


class SherpaSTT:
    """Shared sherpa-onnx streaming recognizer."""

    SAMPLE_RATE = 16000
    MAX_DURATION_SECONDS = 300
    
    

    def __init__(self):
        # self.model_dir = (
        #     Path(__file__).resolve().parents[2]
        #     / "models"
        #     / "sherpa-onnx"
        #     / "sherpa-onnx-streaming-zipformer-en-2023-06-21"
        # )
        self.model_dir = (
    Path(__file__).resolve().parents[2]
    / "models"
    / "sherpa-onnx"
    / "sherpa-onnx-streaming-zipformer-en-2023-06-21"
)

        self.recognizer = None
        self.inference_lock = threading.RLock()
        


    def load_model(self):
        hotwords_file = self.model_dir / "context_words.txt"
        bpe_vocab = self.model_dir / "bpe.vocab"
        """Load the ONNX model once during application startup."""

        if self.recognizer is not None:
            return self.recognizer

        # files = {
        #     "tokens": self.model_dir / "tokens.txt",
        #     "encoder": (
        #         self.model_dir
        #         / "encoder-epoch-99-avg-1.int8.onnx"
        #     ),
        #     "decoder": (
        #         self.model_dir
        #         / "decoder-epoch-99-avg-1.onnx"
        #     ),
        #     "joiner": (
        #         self.model_dir
        #         / "joiner-epoch-99-avg-1.int8.onnx"
        #     ),
        # }
        files = {
        "tokens": self.model_dir / "tokens.txt",
        "encoder": (
            self.model_dir / "encoder-epoch-99-avg-1.onnx"
        ),
        "decoder": (
            self.model_dir / "decoder-epoch-99-avg-1.onnx"
        ),
        "joiner": (
            self.model_dir / "joiner-epoch-99-avg-1.onnx"
        ),
    }
        required_files = {
        **files,
        "context_words": hotwords_file,
        "bpe_vocab": bpe_vocab,
    }

        for name, path in required_files.items():
            if not path.is_file():
                raise FileNotFoundError(
                    f"Sherpa model file missing: {name}: {path}"
                )
        # for name, path in files.items():
        #     if not path.is_file():
        #         raise FileNotFoundError(
        #             f"Sherpa model file missing: {name}: {path}"
        #         )

        print("Loading sherpa-onnx Streaming Zipformer...")

        with self.inference_lock:
            if self.recognizer is None:
                # self.recognizer = (
                #     sherpa_onnx.OnlineRecognizer.from_transducer(
                #         tokens=str(files["tokens"]),
                #         encoder=str(files["encoder"]),
                #         decoder=str(files["decoder"]),
                #         joiner=str(files["joiner"]),
                #         num_threads=2,
                #         sample_rate=self.SAMPLE_RATE,
                #         feature_dim=80,
                #         decoding_method="modified_beam_search",
                #         max_active_paths=4,
                #         enable_endpoint_detection=False,
                #         provider="cpu",
                #         model_type="zipformer",
                #     )
                # )
                self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
    tokens=str(files["tokens"]),
    encoder=str(files["encoder"]),
    decoder=str(files["decoder"]),
    joiner=str(files["joiner"]),

    num_threads=2,
    sample_rate=16000,
    feature_dim=80,

    decoding_method="modified_beam_search",
    max_active_paths=8,

    enable_endpoint_detection=False,
    provider="cpu",
    model_type="zipformer",
    hotwords_file=str(hotwords_file),
hotwords_score=1.5,
modeling_unit="bpe",            
bpe_vocab=str(bpe_vocab),
)

        print("Sherpa-onnx model loaded successfully.")

        return self.recognizer

    def transcribe(self, audio_path: str) -> str:
        """Transcribe a complete audio file using the online recognizer."""

        recognizer = self.load_model()

        samples, sample_rate = sf.read(
            audio_path,
            dtype="float32",
            always_2d=True,
        )

        # Convert stereo or multichannel audio to mono.
        samples = samples.mean(axis=1)

        if samples.size == 0:
            return ""

        if samples.size > sample_rate * self.MAX_DURATION_SECONDS:
            raise ValueError("Audio duration exceeds 5 minutes.")

        stream = recognizer.create_stream()

        with self.inference_lock:
            stream.accept_waveform(
                sample_rate,
                np.ascontiguousarray(samples, dtype=np.float32),
            )

            # Give the model a short trailing context.
            tail = np.zeros(
                int(0.5 * sample_rate),
                dtype=np.float32,
            )
            stream.accept_waveform(sample_rate, tail)
            stream.input_finished()

            while recognizer.is_ready(stream):
                recognizer.decode_stream(stream)

            return recognizer.get_result(stream).strip()


# class SherpaStreamingSession:
#     """Independent streaming session for one WebSocket connection."""

#     SAMPLE_RATE = 16000
#     MAX_DURATION_SECONDS = 300

#     def __init__(self, stt_service: SherpaSTT):
#         self.stt = stt_service
#         self.recognizer = self.stt.load_model()

#         # Every connection gets its own decoder state.
#         self.stream = self.recognizer.create_stream()

#         self.total_samples = 0
#         self.last_partial = ""
#         self.closed = False

#     def push_pcm(self, audio_bytes: bytes):
#         """Accept little-endian PCM16 mono audio and decode incrementally."""

#         if self.closed:
#             return None

#         if not audio_bytes:
#             return None

#         if len(audio_bytes) % 2:
#             raise ValueError("Invalid PCM16 audio: odd byte count.")

#         pcm = np.frombuffer(audio_bytes, dtype="<i2")

#         if pcm.size == 0:
#             return None

#         new_total = self.total_samples + pcm.size

#         if new_total > self.SAMPLE_RATE * self.MAX_DURATION_SECONDS:
#             raise ValueError("Maximum recording duration is 5 minutes.")

#         samples = pcm.astype(np.float32) / 32768.0

#         with self.stt.inference_lock:
#             self.stream.accept_waveform(
#                 self.SAMPLE_RATE,
#                 samples,
#             )

#             while self.recognizer.is_ready(self.stream):
#                 self.recognizer.decode_stream(self.stream)

#             text = self.recognizer.get_result(
#                 self.stream
#             ).strip()

#         self.total_samples = new_total

#         if text and text != self.last_partial:
#             self.last_partial = text
#             return text

#         return None

#     def finish(self) -> str:
#         """Flush pending audio and return the final transcript."""

#         if self.closed:
#             return ""

#         self.closed = True

#         if self.total_samples == 0:
#             return ""

#         with self.stt.inference_lock:
#             # Flush the final acoustic frames.
#             tail = np.zeros(
#                 int(0.5 * self.SAMPLE_RATE),
#                 dtype=np.float32,
#             )

#             self.stream.accept_waveform(
#                 self.SAMPLE_RATE,
#                 tail,
#             )

#             self.stream.input_finished()

#             while self.recognizer.is_ready(self.stream):
#                 self.recognizer.decode_stream(self.stream)

#             return self.recognizer.get_result(
#                 self.stream
#             ).strip()



class SherpaStreamingSession:
    SAMPLE_RATE = 16000
    MAX_DURATION_SECONDS = 300

    def __init__(self, stt_service):
        self.stt = stt_service
        self.recognizer = self.stt.load_model()
        self.stream = self.recognizer.create_stream()

        self.total_samples = 0
        self.last_partial = ""
        self.closed = False

    def push_pcm(self, audio_bytes: bytes):
        """Process each incoming browser audio chunk immediately."""

        if self.closed:
            return None

        if not audio_bytes:
            return None

        if len(audio_bytes) % 2:
            raise ValueError("Invalid PCM16 audio.")

        pcm = np.frombuffer(audio_bytes, dtype="<i2")

        if pcm.size == 0:
            return None

        new_total = self.total_samples + pcm.size

        if new_total > self.SAMPLE_RATE * self.MAX_DURATION_SECONDS:
            raise ValueError("Recording exceeds 5 minutes.")

        samples = pcm.astype(np.float32) / 32768.0

        with self.stt.inference_lock:
            # Feed new audio without waiting for the recording to end.
            self.stream.accept_waveform(
                self.SAMPLE_RATE,
                samples,
            )

            # Decode every available feature frame.
            while self.recognizer.is_ready(self.stream):
                self.recognizer.decode_stream(self.stream)

            # Get the current, revisable hypothesis.
            text = self.recognizer.get_result(
                self.stream
            ).strip()

        self.total_samples = new_total

        if text and text != self.last_partial:
            self.last_partial = text
            return text

        return None

    def finish(self) -> str:
        """Flush remaining audio and return the final hypothesis."""

        if self.closed:
            return ""

        self.closed = True

        if self.total_samples == 0:
            return ""

        with self.stt.inference_lock:
            # Give the model trailing context to finish its last tokens.
            tail = np.zeros(
                int(0.3 * self.SAMPLE_RATE),
                dtype=np.float32,
            )

            self.stream.accept_waveform(
                self.SAMPLE_RATE,
                tail,
            )

            self.stream.input_finished()

            while self.recognizer.is_ready(self.stream):
                self.recognizer.decode_stream(self.stream)

            final_text = self.recognizer.get_result(
                self.stream
            ).strip()

            return final_text
