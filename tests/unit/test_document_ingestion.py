
import pytest

from app.services.knowledge.document_ingestion import ingest_document


def test_ingest_text_document(tmp_path):
    file_path = tmp_path / "services.txt"
    file_path.write_text(
        "BizworldUSA provides business listing services.",
        encoding="utf-8",
    )

    result = ingest_document(str(file_path), "client_001")

    assert result["client_id"] == "client_001"
    assert result["document_name"] == "services.txt"
    assert result["total_chunks"] == 1
    assert result["chunks"][0]["text"] == (
        "BizworldUSA provides business listing services."
    )


def test_ingestion_attaches_client_metadata(tmp_path):
    file_path = tmp_path / "faq.md"
    file_path.write_text("# FAQ\nWe provide franchise services.", encoding="utf-8")

    result = ingest_document(str(file_path), "client_ABC")

    chunk = result["chunks"][0]

    assert chunk["client_id"] == "client_ABC"
    assert chunk["document_id"] == result["document_id"]
    assert chunk["document_name"] == "faq.md"
    assert chunk["chunk_index"] == 0


def test_ingest_unsupported_file_type(tmp_path):
    file_path = tmp_path / "document.pdf"
    file_path.write_text("PDF content", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported document type"):
        ingest_document(str(file_path), "client_001")


def test_ingest_missing_file():
    with pytest.raises(FileNotFoundError):
        ingest_document("missing_document.txt", "client_001")


def test_ingest_empty_document(tmp_path):
    file_path = tmp_path / "empty.txt"
    file_path.write_text("", encoding="utf-8")

    with pytest.raises(ValueError, match="Document is empty"):
        ingest_document(str(file_path), "client_001")


def test_client_id_is_required(tmp_path):
    file_path = tmp_path / "services.txt"
    file_path.write_text("Some content", encoding="utf-8")

    with pytest.raises(ValueError, match="client_id is required"):
        ingest_document(str(file_path), "")
