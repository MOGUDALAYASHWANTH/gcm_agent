import re


def chunk_text(
    text: str,
    max_chars: int = 1000,
    overlap: int = 150,
) -> list[str]:
    """
    Split document text into overlapping chunks.

    Args:
        text: Source document content.
        max_chars: Maximum characters per chunk.
        overlap: Characters shared between consecutive chunks.

    Returns:
        List of cleaned text chunks.
    """
    if not text or not text.strip():
        return []

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than zero")

    if overlap < 0 or overlap >= max_chars:
        raise ValueError("overlap must be between 0 and max_chars")

    text = re.sub(r"\s+", " ", text).strip()

    if len(text) <= max_chars:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + max_chars, len(text))

        # Prefer ending at a word boundary.
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(0, end - overlap)

    return chunks