
import pytest

from app.services.knowledge.knowledge_answer import (
    build_knowledge_answer,
)


def test_build_answer_from_retrieved_documents():
    results = [
        {
            "document_name": "services.txt",
            "document_id": "doc-001",
            "chunk_index": 0,
            "content": "We provide franchise consulting services.",
            "score": 2,
        }
    ]

    result = build_knowledge_answer(results)

    assert result["status"] == "knowledge_found"
    assert "franchise consulting services" in result["message"]
    assert result["sources"][0]["document_name"] == "services.txt"


def test_no_results_returns_fallback():
    result = build_knowledge_answer([])

    assert result["status"] == "knowledge_not_found"
    assert result["sources"] == []


def test_low_relevance_results_return_fallback():
    results = [
        {
            "document_name": "services.txt",
            "content": "Unrelated information.",
            "score": 0,
        }
    ]

    result = build_knowledge_answer(results)

    assert result["status"] == "knowledge_not_found"


def test_duplicate_passages_are_removed():
    passage = "We provide business financing."

    results = [
        {
            "document_name": "services.txt",
            "content": passage,
            "score": 2,
        },
        {
            "document_name": "services.txt",
            "content": passage,
            "score": 2,
        },
    ]

    result = build_knowledge_answer(results)

    assert result["message"].count(passage) == 1
    assert len(result["sources"]) == 1


def test_multiple_sources_are_returned():
    results = [
        {
            "document_name": "services.txt",
            "document_id": "doc-001",
            "chunk_index": 0,
            "content": "We provide franchise services.",
            "score": 2,
        },
        {
            "document_name": "faq.md",
            "document_id": "doc-002",
            "chunk_index": 1,
            "content": "Our team assists business buyers.",
            "score": 1,
        },
    ]

    result = build_knowledge_answer(results, max_sources=2)

    assert len(result["sources"]) == 2


def test_invalid_max_sources_raises_error():
    with pytest.raises(ValueError):
        build_knowledge_answer([], max_sources=0)
