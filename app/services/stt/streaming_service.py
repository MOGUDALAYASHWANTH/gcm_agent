
from pathlib import Path
import os
import tempfile

import numpy as np
import soundfile as sf
import torch
import yaml

from wenet.dataset import processor
from wenet.models.transformer.search import ctc_greedy_search


class WeNetStreamingSession:
    """
    Incremental WeNet session.

    Live results:
        Incremental Conformer encoder + CTC greedy decoding.

    Final result:
        Complete recording passed through the existing offline
        WeNet transcription pipeline.
    """

    SAMPLE_RATE = 16000
    FRAME_LENGTH_SAMPLES = 400
    FRAME_SHIFT_SAMPLES = 160

    CHUNK_SIZE = 16
    SUBSAMPLING_RATE = 6
    RIGHT_CONTEXT = 10

    FEATURE_WINDOW = (
        (CHUNK_SIZE - 1) * SUBSAMPLING_RATE
        + RIGHT_CONTEXT + 1
    )

    FEATURE_STRIDE = CHUNK_SIZE * SUBSAMPLING_RATE
    MAX_DURATION_SECONDS = 300

    def __init__(self, stt_service):
        self.stt = stt_service
        self.model = self.stt.load_model()

        self.device = next(self.model.parameters()).device

        # Preserve the complete original recording for final decoding.
        self.raw_audio_chunks = []

        config_path = self.stt.model_dir / "train.yaml"

        with open(config_path, "r", encoding="utf-8") as file:
            configs = yaml.safe_load(file)

        self.fbank_conf = configs["dataset_conf"]["fbank_conf"]

        self.audio_buffer = np.empty(0, dtype=np.float32)

        self.feature_buffer = torch.empty(
            (0, 80),
            dtype=torch.float32,
            device=self.device,
        )

        # Each session owns its own encoder caches.
        self.att_cache = torch.zeros(
            (0, 0, 0, 0),
            device=self.device,
        )

        self.cnn_cache = torch.zeros(
            (0, 0, 0, 0),
            device=self.device,
        )

        self.encoder_outputs = []
        self.encoder_offset = 0

        self.total_samples = 0
        self.last_partial = ""
        self.closed = False

    def push_pcm(self, audio_bytes: bytes):
        """
        Receive little-endian PCM16 mono audio.

        Returns a new partial transcript when available.
        """

        if self.closed:
            return None

        if not audio_bytes:
            return None

        if len(audio_bytes) % 2 != 0:
            raise ValueError("Invalid PCM16 audio: odd byte count.")

        pcm = np.frombuffer(audio_bytes, dtype="<i2")

        if pcm.size == 0:
            return None

        new_total = self.total_samples + pcm.size

        if new_total > self.SAMPLE_RATE * self.MAX_DURATION_SECONDS:
            raise ValueError("Maximum recording duration is 5 minutes.")

        # Preserve original bytes for final offline transcription.
        self.raw_audio_chunks.append(bytes(audio_bytes))
        self.total_samples = new_total

        samples = pcm.astype(np.float32) / 32768.0

        self.audio_buffer = np.concatenate(
            [self.audio_buffer, samples]
        )

        with self.stt.inference_lock:
            with torch.inference_mode():
                self._extract_features()
                processed = self._process_encoder_chunks()

                if processed:
                    return self._decode_partial()

        return None

    def _extract_features(self):
        """
        Extract fbank features from available audio.

        Keep the overlapping samples required by the 25 ms
        analysis window and 10 ms frame shift.
        """

        frame_length = self.FRAME_LENGTH_SAMPLES
        frame_shift = self.FRAME_SHIFT_SAMPLES

        if self.audio_buffer.size < frame_length:
            return

        num_frames = (
            1
            + (self.audio_buffer.size - frame_length) // frame_shift
        )

        waveform = torch.from_numpy(
            np.ascontiguousarray(self.audio_buffer)
        ).unsqueeze(0)

        sample = {
            "key": "stream",
            "wav": waveform,
            "sample_rate": self.SAMPLE_RATE,
        }

        sample = processor.compute_fbank(
            sample,
            **self.fbank_conf,
        )

        features = sample["feat"].to(self.device)

        self.feature_buffer = torch.cat(
            [self.feature_buffer, features],
            dim=0,
        )

        consumed = num_frames * frame_shift
        self.audio_buffer = self.audio_buffer[consumed:]

    def _process_encoder_chunks(self):
        """
        Process all complete Conformer feature windows.
        """

        processed = False

        while self.feature_buffer.size(0) >= self.FEATURE_WINDOW:

            chunk = self.feature_buffer[
                :self.FEATURE_WINDOW
            ].unsqueeze(0)

            (
                encoder_out,
                self.att_cache,
                self.cnn_cache,
            ) = self.model.forward_encoder_chunk(
                chunk,
                self.encoder_offset,
                -1,
                self.att_cache,
                self.cnn_cache,
            )

            self.encoder_outputs.append(encoder_out)

            self.encoder_offset += encoder_out.size(1)

            self.feature_buffer = self.feature_buffer[
                self.FEATURE_STRIDE:
            ]

            processed = True

        return processed

    def _decode_partial(self):
        """
        Generate an interim transcript using CTC greedy decoding.
        """

        if not self.encoder_outputs:
            return None

        encoder_out = torch.cat(
            self.encoder_outputs,
            dim=1,
        )

        ctc_probs = self.model.ctc_logprobs(encoder_out)

        encoder_lengths = torch.tensor(
            [encoder_out.size(1)],
            dtype=torch.long,
            device=self.device,
        )

        results = ctc_greedy_search(
            ctc_probs,
            encoder_lengths,
            blank_id=0,
        )

        tokens = results[0].tokens

        text, _ = self.model.tokenizer.detokenize(tokens)

        text = text.strip()

        if text and text != self.last_partial:
            self.last_partial = text
            return text

        return None

    def finish(self) -> str:
        """
        Finalize using the complete original recording and
        the established offline WeNet transcription pipeline.
        """

        if self.closed:
            return ""

        self.closed = True

        audio_path = None

        try:
            if not self.raw_audio_chunks:
                return ""

            pcm_bytes = b"".join(self.raw_audio_chunks)

            if len(pcm_bytes) % 2 != 0:
                raise ValueError("Invalid final PCM16 audio length.")

            audio = np.frombuffer(
                pcm_bytes,
                dtype="<i2",
            )

            if audio.size == 0:
                return ""

            waveform = audio.astype(np.float32) / 32768.0

            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                delete=False,
            ) as temp:
                audio_path = temp.name

            sf.write(
                audio_path,
                waveform,
                self.SAMPLE_RATE,
                subtype="PCM_16",
            )

            # Uses WeNetSTT.transcribe(), including its shared
            # inference lock and existing offline decoder.
            final_text = self.stt.transcribe(audio_path)

            return final_text.strip()

        finally:
            self.raw_audio_chunks.clear()

            if audio_path and os.path.exists(audio_path):
                try:
                    os.remove(audio_path)
                except OSError:
                    pass
