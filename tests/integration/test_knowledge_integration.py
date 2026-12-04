
import uuid

import pytest
from sqlalchemy import text

from app.database.session import SessionLocal
from app.services.knowledge.knowledge_service import (
    ingest_and_store_document,
    retrieve_knowledge,
)


def get_existing_clients(db, count=2):
    result = db.execute(
        text(
            "SELECT TOP (:count) clientId "
            "FROM dbo.Clients ORDER BY clientId"
        ),
        {"count": count},
    )

    return result.scalars().all()


def cleanup_documents(db, document_ids):
    valid_ids = [value for value in document_ids if value]

    if not valid_ids:
        return

    for document_id in valid_ids:
        db.execute(
            text(
                """
                DELETE FROM gcm_agent.KnowledgeChunks
                WHERE documentId = :document_id
                """
            ),
            {"document_id": document_id},
        )

    db.commit()


def test_real_database_ingestion_and_retrieval(tmp_path):
    db = SessionLocal()
    document_id = None

    try:
        clients = get_existing_clients(db, 1)

        if not clients:
            pytest.skip("No registered clients found in dbo.Clients")

        client_id = clients[0]

        unique_token = "gcmrag" + uuid.uuid4().hex

        file_path = tmp_path / "integration_knowledge.txt"
        file_path.write_text(
            f"BizworldUSA provides franchise services. "
            f"Integration verification token: {unique_token}",
            encoding="utf-8",
        )

        result = ingest_and_store_document(
            db=db,
            file_path=str(file_path),
            client_id=str(client_id),
        )

        document_id = result["document_id"]

        assert result["status"] == "success"
        assert result["total_chunks"] >= 1

        retrieved = retrieve_knowledge(
            db=db,
            client_id=str(client_id),
            query=unique_token,
        )

        assert len(retrieved) >= 1
        assert any(
            item["document_id"] == document_id
            for item in retrieved
        )

    finally:
        cleanup_documents(db, [document_id])
        db.close()


def test_real_database_client_isolation(tmp_path):
    db = SessionLocal()
    document_ids = []

    try:
        clients = get_existing_clients(db, 2)

        if len(clients) < 2:
            pytest.skip(
                "At least two registered clients are required "
                "for the client isolation test"
            )

        client_a, client_b = clients

        unique_token = "gcmisolation" + uuid.uuid4().hex

        file_a = tmp_path / "client_a.txt"
        file_b = tmp_path / "client_b.txt"

        file_a.write_text(
            f"Client A private information: {unique_token}",
            encoding="utf-8",
        )

        file_b.write_text(
            f"Client B private information: {unique_token}",
            encoding="utf-8",
        )

        result_a = ingest_and_store_document(
            db=db,
            file_path=str(file_a),
            client_id=str(client_a),
        )

        document_ids.append(result_a["document_id"])

        result_b = ingest_and_store_document(
            db=db,
            file_path=str(file_b),
            client_id=str(client_b),
        )

        document_ids.append(result_b["document_id"])

        results_a = retrieve_knowledge(
            db=db,
            client_id=str(client_a),
            query=unique_token,
        )

        results_b = retrieve_knowledge(
            db=db,
            client_id=str(client_b),
            query=unique_token,
        )

        assert any(
            item["document_id"] == result_a["document_id"]
            for item in results_a
        )

        assert not any(
            item["document_id"] == result_b["document_id"]
            for item in results_a
        )

        assert any(
            item["document_id"] == result_b["document_id"]
            for item in results_b
        )

        assert not any(
            item["document_id"] == result_a["document_id"]
            for item in results_b
        )

    finally:
        cleanup_documents(db, document_ids)
        db.close()
