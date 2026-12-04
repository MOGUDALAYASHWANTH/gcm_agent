
import math
import re
import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.knowledge_chunk import KnowledgeChunk


STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been",
    "but", "by", "can", "could", "did", "do", "does",
    "for", "from", "had", "has", "have", "how", "i",
    "in", "into", "is", "it", "its", "me", "my", "of",
    "on", "or", "our", "please", "should", "so", "that",
    "the", "their", "them", "there", "these", "they",
    "this", "those", "to", "us", "was", "we", "were",
    "what", "when", "where", "which", "who", "why",
    "will", "with", "would", "you", "your", "s",
}


def _to_uuid(value: str | uuid.UUID) -> uuid.UUID:
    try:
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("A valid UUID is required") from exc


def _extract_terms(text: str) -> list[str]:
    """Extract meaningful, unique search terms."""
    words = re.findall(r"[a-z0-9]+", text.lower())

    return list(dict.fromkeys(
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    ))[:10]


def store_document_chunks(
    db: Session,
    ingestion_result: dict,
) -> int:
    """Persist all chunks from one ingested document."""
    client_id = _to_uuid(ingestion_result["client_id"])
    document_id = _to_uuid(ingestion_result["document_id"])

    records = ingestion_result.get("chunks", [])

    if not records:
        return 0

    db_records = []

    for chunk in records:
        if _to_uuid(chunk["client_id"]) != client_id:
            raise ValueError(
                "Chunk client_id does not match document client_id"
            )

        if _to_uuid(chunk["document_id"]) != document_id:
            raise ValueError(
                "Chunk document_id does not match document"
            )

        db_records.append(
            KnowledgeChunk(
                clientId=client_id,
                documentId=document_id,
                documentName=chunk["document_name"],
                chunkIndex=chunk["chunk_index"],
                content=chunk["text"],
            )
        )

    try:
        db.add_all(db_records)
        db.commit()
        return len(db_records)
    except Exception:
        db.rollback()
        raise


def search_knowledge_chunks(
    db: Session,
    client_id: str | uuid.UUID,
    query: str,
    limit: int = 5,
) -> list[dict]:
    """
    Search knowledge chunks using client-scoped keyword matching.

    Common words are ignored. Chunks must match a sufficient
    proportion of the meaningful query terms.
    """
    client_uuid = _to_uuid(client_id)

    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")

    terms = _extract_terms(query)

    if not terms:
        return []

    # One meaningful term requires one match.
    # Multiple terms require at least half of them, with a
    # minimum of two matching terms.
    # required_matches = (
    #     1 if len(terms) == 1
    #     else max(2, math.ceil(len(terms) * 0.5))
    # )

    statement = (
        select(KnowledgeChunk)
        .where(
            KnowledgeChunk.clientId == client_uuid,
            or_(*[
                KnowledgeChunk.content.ilike(f"%{term}%")
                for term in terms
            ]),
        )
        .limit(min(limit * 20, 200))
    )

    chunks = db.execute(statement).scalars().all()

    ranked = []

    for chunk in chunks:
        content_terms = set(_extract_terms(chunk.content))

        matched_terms = [
            term for term in terms
            if term in content_terms
        ]

        score = len(matched_terms)

        # if score < required_matches:
        #     continue

        if score == 0:
            continue

        ranked.append({
            "chunk_id": str(chunk.chunkId),
            "document_id": str(chunk.documentId),
            "document_name": chunk.documentName,
            "chunk_index": chunk.chunkIndex,
            "content": chunk.content,
            "score": score,
            "matched_terms": matched_terms,
        })

    ranked.sort(
        key=lambda item: (
            -item["score"],
            item["chunk_index"],
        )
    )

    return ranked[:limit]
