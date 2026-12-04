
from pathlib import Path
from uuid import uuid4

from app.services.knowledge.document_chunker import chunk_text


SUPPORTED_EXTENSIONS = {".txt", ".md"}


def ingest_document(
    file_path: str,
    client_id: str,
    max_chars: int = 1000,
    overlap: int = 150,
) -> dict:
    """
    Load a text or Markdown document and convert it into
    client-scoped text chunks.
    """
    if not client_id or not client_id.strip():
        raise ValueError("client_id is required")

    path = Path(file_path)

    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Document not found: {file_path}")

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported document type: {path.suffix}. "
            "Only .txt and .md files are supported."
        )

    content = path.read_text(encoding="utf-8")

    if not content.strip():
        raise ValueError("Document is empty")

    chunks = chunk_text(
        content,
        max_chars=max_chars,
        overlap=overlap,
    )

    document_id = str(uuid4())

    chunk_records = [
        {
            "client_id": client_id,
            "document_id": document_id,
            "document_name": path.name,
            "chunk_index": index,
            "text": chunk,
        }
        for index, chunk in enumerate(chunks)
    ]

    return {
        "client_id": client_id,
        "document_id": document_id,
        "document_name": path.name,
        "total_chunks": len(chunk_records),
        "chunks": chunk_records,
    }
