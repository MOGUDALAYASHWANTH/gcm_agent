
import uuid

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.main import app
from app.api.dependencies import get_current_client
from app.database.session import SessionLocal, get_db
from app.models import (
    Conversation,
    ConversationContext,
    Message,
    User,
    Visitor,
    VisitorSession,
)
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


@pytest.fixture
def history_test_environment():

    db = SessionLocal()
    client_id = get_active_client_id(db)

    if client_id is None:
        db.close()
        pytest.skip("No active client found in dbo.Clients")

    authenticated_client = {
        "client_id": client_id,
        "client_name": "bizworldusa",
    }

    def override_authentication():
        return authenticated_client

    def override_database():
        yield db

    app.dependency_overrides[get_current_client] = (
        override_authentication
    )
    app.dependency_overrides[get_db] = override_database

    test_client = TestClient(app)

    try:
        yield db, authenticated_client, test_client

    finally:
        app.dependency_overrides.clear()
        db.rollback()
        db.close()


def cleanup_test_records(db, client_id, conversation_id, user_id=None,
                         visitor_id=None):

    db.query(Message).filter(
        Message.clientId == client_id,
        Message.conversationId == conversation_id,
    ).delete(synchronize_session=False)

    db.query(ConversationContext).filter(
        ConversationContext.clientId == client_id,
        ConversationContext.conversationId == conversation_id,
    ).delete(synchronize_session=False)

    db.query(Conversation).filter(
        Conversation.clientId == client_id,
        Conversation.conversationId == conversation_id,
    ).delete(synchronize_session=False)

    if visitor_id is not None:

        db.query(VisitorSession).filter(
            VisitorSession.clientId == client_id,
            VisitorSession.visitorId == visitor_id,
        ).delete(synchronize_session=False)

        db.query(Visitor).filter(
            Visitor.clientId == client_id,
            Visitor.visitorId == visitor_id,
        ).delete(synchronize_session=False)

    if user_id is not None:

        db.query(User).filter(
            User.clientId == client_id,
            User.userId == user_id,
        ).delete(synchronize_session=False)

    db.commit()


def add_test_messages(db, client_id, conversation_id):

    db.add_all([
        Message(
            clientId=client_id,
            conversationId=conversation_id,
            role="USER",
            messageType="TEXT",
            content="I want to buy a franchise",
        ),
        Message(
            clientId=client_id,
            conversationId=conversation_id,
            role="ASSISTANT",
            messageType="TEXT",
            content="How can I help you?",
        ),
    ])

    db.flush()


def test_registered_user_history_with_sql_server(
    history_test_environment,
):

    db, authenticated_client, api_client = history_test_environment

    external_user_id = f"HISTORY-TEST-{uuid.uuid4()}"

    identity = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
        external_user_id=external_user_id,
    )

    conversation_id = identity["conversation"].conversationId
    user_id = identity["user_id"]
    client_id = identity["client_id"]

    try:
        add_test_messages(db, client_id, conversation_id)
        db.commit()

        response = api_client.get(
            f"/api/v1/conversations/{conversation_id}/messages",
            params={
                "external_user_id": external_user_id,
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert data["conversation_id"] == str(conversation_id)
        assert len(data["messages"]) == 2
        assert data["messages"][0]["role"] == "USER"
        assert data["messages"][0]["content"] == (
            "I want to buy a franchise"
        )
        assert data["messages"][1]["role"] == "ASSISTANT"

    finally:
        cleanup_test_records(
            db,
            client_id,
            conversation_id,
            user_id=user_id,
        )


def test_visitor_history_with_sql_server(
    history_test_environment,
):

    db, authenticated_client, api_client = history_test_environment

    identity = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
    )

    conversation_id = identity["conversation"].conversationId
    visitor_id = identity["visitor_id"]
    client_id = identity["client_id"]
    visitor_token = identity["visitor_session_token"]

    try:
        add_test_messages(db, client_id, conversation_id)
        db.commit()

        response = api_client.get(
            f"/api/v1/conversations/{conversation_id}/messages",
            headers={
                "X-Visitor-Session-Token": visitor_token,
            },
        )

        assert response.status_code == 200

        data = response.json()

        assert len(data["messages"]) == 2
        assert data["messages"][0]["content"] == (
            "I want to buy a franchise"
        )

    finally:
        cleanup_test_records(
            db,
            client_id,
            conversation_id,
            visitor_id=visitor_id,
        )


def test_closed_conversation_history_with_sql_server(
    history_test_environment,
):

    db, authenticated_client, api_client = history_test_environment

    external_user_id = f"CLOSED-HISTORY-{uuid.uuid4()}"

    identity = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
        external_user_id=external_user_id,
    )

    conversation = identity["conversation"]
    conversation_id = conversation.conversationId
    user_id = identity["user_id"]
    client_id = identity["client_id"]

    try:
        add_test_messages(db, client_id, conversation_id)

        conversation.status = "CLOSED"
        db.commit()

        response = api_client.get(
            f"/api/v1/conversations/{conversation_id}/messages",
            params={
                "external_user_id": external_user_id,
            },
        )

        assert response.status_code == 200
        assert len(response.json()["messages"]) == 2

    finally:
        cleanup_test_records(
            db,
            client_id,
            conversation_id,
            user_id=user_id,
        )


def test_wrong_user_cannot_access_conversation_history(
    history_test_environment,
):

    db, authenticated_client, api_client = history_test_environment

    external_user_id = f"OWNER-{uuid.uuid4()}"
    wrong_external_user_id = f"WRONG-{uuid.uuid4()}"

    identity = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
        external_user_id=external_user_id,
    )

    conversation_id = identity["conversation"].conversationId
    user_id = identity["user_id"]
    client_id = identity["client_id"]

    try:
        add_test_messages(db, client_id, conversation_id)
        db.commit()

        response = api_client.get(
            f"/api/v1/conversations/{conversation_id}/messages",
            params={
                "external_user_id": wrong_external_user_id,
            },
        )

        assert response.status_code == 404

    finally:
        cleanup_test_records(
            db,
            client_id,
            conversation_id,
            user_id=user_id,
        )
