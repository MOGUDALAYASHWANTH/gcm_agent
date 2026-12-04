
from unittest.mock import MagicMock

from app.services.actions import knowledge_action


def test_knowledge_action_returns_grounded_answer(monkeypatch):
    monkeypatch.setattr(
        knowledge_action,
        "retrieve_knowledge",
        lambda **kwargs: [
            {
                "document_name": "services.txt",
                "document_id": "doc-001",
                "chunk_index": 0,
                "content": "We provide franchise consulting.",
                "score": 2,
            }
        ],
    )

    result = knowledge_action.handle_knowledge({
        "db": MagicMock(),
        "client_id": "client-001",
        "query": "franchise consulting",
    })

    assert result["status"] == "knowledge_found"
    assert result["action"] == "answer_from_knowledge"
    assert len(result["sources"]) == 1


def test_knowledge_action_returns_not_found(monkeypatch):
    monkeypatch.setattr(
        knowledge_action,
        "retrieve_knowledge",
        lambda **kwargs: [],
    )

    result = knowledge_action.handle_knowledge({
        "db": MagicMock(),
        "client_id": "client-001",
        "query": "unknown topic",
    })

    assert result["status"] == "knowledge_not_found"
    assert result["sources"] == []
