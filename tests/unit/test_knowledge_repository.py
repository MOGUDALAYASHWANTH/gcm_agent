
import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.knowledge.knowledge_repository import (
    store_document_chunks,
    search_knowledge_chunks,
)


CLIENT_ID = str(uuid.uuid4())
DOCUMENT_ID = str(uuid.uuid4())


def sample_ingestion_result():
    return {
        "client_id": CLIENT_ID,
        "document_id": DOCUMENT_ID,
        "document_name": "services.txt",
        "chunks": [
            {
                "client_id": CLIENT_ID,
                "document_id": DOCUMENT_ID,
                "document_name": "services.txt",
                "chunk_index": 0,
                "text": "We provide franchise and business services.",
            },
            {
                "client_id": CLIENT_ID,
                "document_id": DOCUMENT_ID,
                "document_name": "services.txt",
                "chunk_index": 1,
                "text": "We provide business financing services.",
            },
        ],
    }


def test_store_document_chunks():
    db = MagicMock()

    count = store_document_chunks(db, sample_ingestion_result())

    assert count == 2
    db.add_all.assert_called_once()
    db.commit.assert_called_once()

    records = db.add_all.call_args.args[0]
    assert records[0].clientId == uuid.UUID(CLIENT_ID)
    assert records[0].documentId == uuid.UUID(DOCUMENT_ID)


def test_store_rejects_mismatched_client():
    db = MagicMock()
    data = sample_ingestion_result()
    data["chunks"][0]["client_id"] = str(uuid.uuid4())

    with pytest.raises(ValueError, match="client_id"):
        store_document_chunks(db, data)

    db.add_all.assert_not_called()


def test_store_rolls_back_on_database_error():
    db = MagicMock()
    db.commit.side_effect = RuntimeError("Database error")

    with pytest.raises(RuntimeError):
        store_document_chunks(db, sample_ingestion_result())

    db.rollback.assert_called_once()


def test_search_returns_ranked_results():
    db = MagicMock()

    db.execute.return_value.scalars.return_value.all.return_value = [
        SimpleNamespace(
            chunkId=uuid.uuid4(),
            documentId=uuid.UUID(DOCUMENT_ID),
            documentName="services.txt",
            chunkIndex=0,
            content="Franchise and business services are available.",
        ),
        SimpleNamespace(
            chunkId=uuid.uuid4(),
            documentId=uuid.UUID(DOCUMENT_ID),
            documentName="services.txt",
            chunkIndex=1,
            content="Business financing is available.",
        ),
    ]

    results = search_knowledge_chunks(
        db,
        CLIENT_ID,
        "franchise business",
        limit=5,
    )

    assert len(results) == 2
    assert results[0]["score"] == 2
    assert results[1]["score"] == 1


def test_search_rejects_invalid_client_id():
    db = MagicMock()

    with pytest.raises(ValueError, match="UUID"):
        search_knowledge_chunks(db, "invalid-client-id", "franchise")

    db.execute.assert_not_called()


def test_search_rejects_invalid_limit():
    db = MagicMock()

    with pytest.raises(ValueError, match="limit"):
        search_knowledge_chunks(db, CLIENT_ID, "franchise", limit=100)

    db.execute.assert_not_called()
