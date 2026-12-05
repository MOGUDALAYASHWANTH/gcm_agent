
import argparse
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio
import yaml
import threading

from wenet.cli.model import init_model
from wenet.dataset import processor
from wenet.utils.init_tokenizer import init_tokenizer


class WeNetSTT:
    def __init__(self, device="cpu"):
        self.device = device

        self.model_dir = (
            Path(__file__).resolve().parents[2]
            / "models"
            / "wenet"
            / "20210728_u2pp_conformer_exp"
        )

        self.model = None
        self.inference_lock = threading.RLock()

    def compute_feature(self, wav_file):
        """
        Decode WAV using SoundFile instead of torchaudio.load.
        Extract features using WeNet's original feature pipeline.
        """

        # Read audio as float32, shape: [samples, channels]
        waveform, sample_rate = sf.read(
            str(wav_file),
            dtype="float32",
            always_2d=True
        )

        # Convert stereo/multichannel audio to mono.
        waveform = waveform.mean(axis=1)

        # Convert to PyTorch channel-first format.
        waveform = torch.from_numpy(
            np.ascontiguousarray(waveform)
        ).unsqueeze(0)

        sample = {
            "key": str(wav_file),
            "wav": waveform,
            "sample_rate": sample_rate
        }

        # Resample to the model's expected sample rate.
        sample = processor.resample(sample, 16000)

        # Extract original GigaSpeech filterbank features.
        with open(
            self.model_dir / "train.yaml",
            "r",
            encoding="utf-8"
        ) as file:
            configs = yaml.safe_load(file)

        fbank_conf = configs["dataset_conf"]["fbank_conf"]

        sample = processor.compute_fbank(
            sample,
            **fbank_conf
        )

        return sample["feat"]

    def load_model(self):
        if self.model is not None:
            return self.model

        config_path = self.model_dir / "train.yaml"
        checkpoint_path = self.model_dir / "final.pt"
        cmvn_path = self.model_dir / "global_cmvn"
        bpe_path = self.model_dir / "train_xl_unigram5000.model"
        units_path = self.model_dir / "units.txt"

        required_files = [
            config_path,
            checkpoint_path,
            cmvn_path,
            bpe_path,
            units_path
        ]

        for path in required_files:
            if not path.exists():
                raise FileNotFoundError(
                    f"Required model file missing: {path}"
                )

        with open(config_path, "r", encoding="utf-8") as file:
            configs = yaml.safe_load(file)

        # Runtime compatibility configuration.
        configs["model"] = "asr_model"

        configs["cmvn"] = "global_cmvn"
        configs["cmvn_conf"] = {
            "cmvn_file": str(cmvn_path),
            "is_json_cmvn": configs.get("is_json_cmvn", True)
        }

        configs["tokenizer"] = "bpe"
        configs["tokenizer_conf"] = {
            "bpe_path": str(bpe_path),
            "symbol_table_path": str(units_path),
            "non_lang_syms_path": None,
            "split_with_space": True
        }

        args = argparse.Namespace(
            checkpoint=str(checkpoint_path),
            jit=False
        )

        model, configs = init_model(args, configs)

        tokenizer = init_tokenizer(configs)

        model.tokenizer = tokenizer

        # Replace WeNet's TorchCodec-dependent feature loader.
        model.compute_feature = self.compute_feature

        model = model.to(self.device)
        model.eval()

        self.model = model

        print("WeNet model loaded successfully.")

        return self.model

    # def transcribe(self, audio_path: str) -> str:
    #     model = self.load_model()

    #     result = model.transcribe(audio_path)

    #     if isinstance(result, dict):
    #         return result.get("text", "")

    #     return str(result)
    
    # def transcribe(self, audio_path: str) -> str:
    #     model = self.load_model()

    #     with torch.inference_mode():
    #         result = model.transcribe(audio_path)

    #     if isinstance(result, str):
    #         return result.strip()

    #     if isinstance(result, dict):
    #         return result.get("text", "").strip()

    #     text = getattr(result, "text", None)
    #     if isinstance(text, str):
    #         return text.strip()

    #     raise TypeError(
    #         f"Unexpected transcription result type: {type(result).__name__}"
    #     )
    # def transcribe(self, audio_path: str) -> str:
    #     with self.inference_lock:
    #         model = self.load_model()

    #         with torch.inference_mode():
    #             result = model.transcribe(audio_path)

    #         if isinstance(result, str):
    #             return result.strip()

    #         if isinstance(result, dict):
    #             return result.get("text", "").strip()

    #         text = getattr(result, "text", None)

    #         if isinstance(text, str):
    #             return text.strip()

    #         raise TypeError(
    #             f"Unexpected transcription result type: "
    #             f"{type(result).__name__}"
    #         )
    def transcribe(self, audio_path: str) -> str:
        if self.model is None:
            raise RuntimeError("WeNet model is not loaded")

        with self.inference_lock:
            result = self.model.transcribe(audio_path)

        return result.text

