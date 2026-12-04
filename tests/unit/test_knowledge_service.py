
from unittest.mock import MagicMock

import pytest

from app.services.knowledge import knowledge_service


def test_ingest_and_store_document(tmp_path, monkeypatch):
    file_path = tmp_path / "services.txt"
    file_path.write_text(
        "BizworldUSA provides franchise services.",
        encoding="utf-8",
    )

    def fake_store(db, ingestion_result):
        assert ingestion_result["document_name"] == "services.txt"
        assert ingestion_result["client_id"] == "client-001"
        return 1

    monkeypatch.setattr(
        knowledge_service,
        "store_document_chunks",
        fake_store,
    )

    db = MagicMock()

    result = knowledge_service.ingest_and_store_document(
        db=db,
        file_path=str(file_path),
        client_id="client-001",
    )

    assert result["status"] == "success"
    assert result["total_chunks"] == 1
    assert result["document_name"] == "services.txt"


def test_ingestion_failure_does_not_store(tmp_path, monkeypatch):
    def fake_ingest(**kwargs):
        raise ValueError("Invalid document")

    store_mock = MagicMock()

    monkeypatch.setattr(
        knowledge_service,
        "ingest_document",
        fake_ingest,
    )

    monkeypatch.setattr(
        knowledge_service,
        "store_document_chunks",
        store_mock,
    )

    with pytest.raises(ValueError, match="Invalid document"):
        knowledge_service.ingest_and_store_document(
            db=MagicMock(),
            file_path="invalid.txt",
            client_id="client-001",
        )

    store_mock.assert_not_called()


def test_retrieve_knowledge_calls_repository(monkeypatch):
    expected_results = [
        {
            "document_name": "services.txt",
            "content": "We provide franchise services.",
            "score": 1,
        }
    ]

    def fake_search(db, client_id, query, limit):
        assert client_id == "client-001"
        assert query == "franchise services"
        assert limit == 5
        return expected_results

    monkeypatch.setattr(
        knowledge_service,
        "search_knowledge_chunks",
        fake_search,
    )

    results = knowledge_service.retrieve_knowledge(
        db=MagicMock(),
        client_id="client-001",
        query="franchise services",
    )

    assert results == expected_results


def test_empty_query_returns_no_results(monkeypatch):
    search_mock = MagicMock()

    monkeypatch.setattr(
        knowledge_service,
        "search_knowledge_chunks",
        search_mock,
    )

    results = knowledge_service.retrieve_knowledge(
        db=MagicMock(),
        client_id="client-001",
        query="   ",
    )

    assert results == []
    search_mock.assert_not_called()
