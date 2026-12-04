
import uuid
import hashlib

import pytest

from sqlalchemy import text, select

from app.database.session import SessionLocal
from app.models import VisitorSession

from app.services.identity.identity_service import (
    resolve_identity_and_conversation,
)


def get_active_client_id(db):
    return db.execute(
        text("""
            SELECT TOP (1) clientId
            FROM dbo.Clients
            WHERE isActive = 1
            ORDER BY clientId
        """)
    ).scalar_one_or_none()


def test_anonymous_identity_with_sql_server():

    with SessionLocal() as db:
        try:
            client_id = get_active_client_id(db)

            if client_id is None:
                pytest.skip("No active client found in dbo.Clients")

            authenticated_client = {
                "client_id": client_id,
                "client_name": "IntegrationTest",
            }

            result = resolve_identity_and_conversation(
                db=db,
                authenticated_client=authenticated_client,
            )

            assert result["visitor_id"] is not None
            assert result["conversation_id"] is not None

            token = result["visitor_session_token"]

            assert token is not None

            token_hash = hashlib.sha256(
                token.encode("utf-8")
            ).digest()

            assert len(token_hash) == 32

            stored_session = db.scalar(
                select(VisitorSession).where(
                    VisitorSession.clientId == client_id,
                    VisitorSession.sessionTokenHash == token_hash,
                )
            )

            assert stored_session is not None

            # Validate that the same visitor can continue.
            second_result = resolve_identity_and_conversation(
                db=db,
                authenticated_client=authenticated_client,
                conversation_id=result["conversation_id"],
                visitor_session_token=token,
            )

            assert (
                second_result["conversation_id"]
                == result["conversation_id"]
            )

            assert second_result["visitor_id"] == result["visitor_id"]

        finally:
            # Keep integration test data out of the database.
            db.rollback()


def test_registered_identity_with_sql_server():

    with SessionLocal() as db:
        try:
            client_id = get_active_client_id(db)

            if client_id is None:
                pytest.skip("No active client found in dbo.Clients")

            authenticated_client = {
                "client_id": client_id,
                "client_name": "IntegrationTest",
            }

            external_user_id = f"TEST-{uuid.uuid4()}"

            result = resolve_identity_and_conversation(
                db=db,
                authenticated_client=authenticated_client,
                external_user_id=external_user_id,
            )

            assert result["user_id"] is not None
            assert result["visitor_id"] is None
            assert result["conversation_id"] is not None
            assert result["visitor_session_token"] is None

        finally:
            # Roll back all records created by this test.
            db.rollback()
