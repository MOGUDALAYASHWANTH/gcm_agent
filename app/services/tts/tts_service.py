
from io import BytesIO

from gtts import gTTS
from gtts.lang import tts_langs

from app.services.tts.language_detector import (
    detect_language,
    get_language_name,
)

from app.services.tts.text_chunker import chunk_text


class TTSService:

    def __init__(self):
        self.supported_languages = tts_langs()

    def detect_language(self, text: str) -> str:
        language = detect_language(text)

        if language not in self.supported_languages:
            raise ValueError(
                f"Detected language '{language}' is not supported."
            )

        return language

    def generate_audio(
        self,
        text: str,
        lang: str | None = None,
    ) -> bytes:

        text = text.strip()

        if not text:
            raise ValueError("Please enter some text.")

        if lang is None:
            lang = self.detect_language(text)

        if lang not in self.supported_languages:
            raise ValueError(
                f"Language '{lang}' is not supported."
            )

        audio_buffer = BytesIO()

        tts = gTTS(
            text=text,
            lang=lang,
            slow=False,
        )

        tts.write_to_fp(audio_buffer)

        return audio_buffer.getvalue()

    def generate_chunks(
        self,
        text: str,
        lang: str | None = None,
        max_chunk_length: int = 200,
    ):
        text = text.strip()

        if not text:
            raise ValueError("Please enter some text.")

        if lang is None:
            lang = self.detect_language(text)

        chunks = chunk_text(
            text,
            max_length=max_chunk_length,
        )

        total = len(chunks)

        for index, chunk in enumerate(chunks):
            audio = self.generate_audio(
                text=chunk,
                lang=lang,
            )

            yield {
                "index": index,
                "total": total,
                "language": lang,
                "language_name": get_language_name(lang),
                "text": chunk,
                "audio": audio,
            }
