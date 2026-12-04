
import re


def chunk_text(
    text: str,
    max_length: int = 200,
) -> list[str]:
    """
    Split text into TTS-friendly chunks.

    Priority:
    1. Sentences
    2. Words
    3. Characters for unusually long words
    """

    if max_length < 1:
        raise ValueError("max_length must be positive.")

    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return []

    sentences = re.split(
        r"(?<=[.!?।॥！？])\s+",
        text,
    )

    chunks = []
    current = ""

    for sentence in sentences:
        sentence = sentence.strip()

        if not sentence:
            continue

        if len(sentence) <= max_length:
            candidate = f"{current} {sentence}".strip()

            if len(candidate) <= max_length:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = sentence

            continue

        if current:
            chunks.append(current)
            current = ""

        words = sentence.split()

        for word in words:
            if len(word) > max_length:
                if current:
                    chunks.append(current)
                    current = ""

                for start in range(0, len(word), max_length):
                    chunks.append(word[start:start + max_length])

                continue

            candidate = f"{current} {word}".strip()

            if len(candidate) <= max_length:
                current = candidate
            else:
                if current:
                    chunks.append(current)
                current = word

    if current:
        chunks.append(current)

    return chunks
