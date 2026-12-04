
from sqlalchemy.orm import Session

from app.services.knowledge.document_ingestion import ingest_document
from app.services.knowledge.knowledge_repository import (
    store_document_chunks,
    search_knowledge_chunks,
)


def ingest_and_store_document(
    db: Session,
    file_path: str,
    client_id: str,
) -> dict:
    """
    Ingest a document and persist its chunks in SQL Server.
    """
    ingestion_result = ingest_document(
        file_path=file_path,
        client_id=client_id,
    )

    stored_count = store_document_chunks(
        db=db,
        ingestion_result=ingestion_result,
    )

    return {
        "status": "success",
        "client_id": client_id,
        "document_id": ingestion_result["document_id"],
        "document_name": ingestion_result["document_name"],
        "total_chunks": stored_count,
        "message": "Document successfully ingested and stored.",
    }


def retrieve_knowledge(
    db: Session,
    client_id: str,
    query: str,
    limit: int = 5,
) -> list[dict]:
    """
    Retrieve relevant knowledge chunks for an authenticated client.
    """
    if not query or not query.strip():
        return []

    return search_knowledge_chunks(
        db=db,
        client_id=client_id,
        query=query,
        limit=limit,
    )
