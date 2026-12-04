import pytest

from app.services.knowledge.document_chunker import chunk_text


def test_empty_text_returns_empty_list():
    assert chunk_text("") == []


def test_short_text_returns_single_chunk():
    text = "BizworldUSA provides business listing services."

    assert chunk_text(text) == [text]


def test_long_text_creates_multiple_chunks():
    text = " ".join(["business listing information"] * 100)

    chunks = chunk_text(text, max_chars=300, overlap=50)

    assert len(chunks) > 1
    assert all(len(chunk) <= 300 for chunk in chunks)


def test_chunks_preserve_content():
    text = " ".join(["important information"] * 50)

    chunks = chunk_text(text, max_chars=200, overlap=40)
    combined = " ".join(chunks)

    assert "important information" in combined


def test_invalid_overlap_raises_error():
    with pytest.raises(ValueError):
        chunk_text("Some text", max_chars=100, overlap=100)