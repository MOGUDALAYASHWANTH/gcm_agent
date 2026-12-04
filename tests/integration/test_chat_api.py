
import pytest

from unittest.mock import patch
from fastapi.testclient import TestClient

from app.main import app
from app.api.dependencies import get_current_client


from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.database.session import get_db


client = TestClient(app)


# @pytest.fixture(autouse=True)
# def override_authentication():

#     app.dependency_overrides[get_current_client] = lambda: {
#         "client_id": 10,
#         "client_name": "bizworldusa",
#         "feature_id": 2
#     }

#     yield

#     app.dependency_overrides.clear()



@pytest.fixture(autouse=True)
def override_authentication():

    app.dependency_overrides[get_current_client] = lambda: {
        "client_id": 10,
        "client_name": "bizworldusa",
        "feature_id": 2
    }

    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db

    yield

    app.dependency_overrides.clear()



@patch(
    "app.api.routes.chat.process_authenticated_client_message"
)
def test_successful_chat_request(mock_process):

    mock_process.return_value = {
        "status": "matched",
        "entity": "franchise",
        "intent": "BUY",
        "action": "franchise_buy",
        "message": None
    }

    response = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": "integration_001",
            "message": "I want to buy a franchise"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "matched"
    assert data["entity"] == "franchise"
    assert data["intent"] == "BUY"
    assert data["action"] == "franchise_buy"


@patch(
    "app.api.routes.chat.process_authenticated_client_message"
)
def test_clarification_response(mock_process):

    mock_process.return_value = {
        "status": "clarification_required",
        "entity": "franchise",
        "intent": None,
        "action": None,
        "matched_intents": ["BUY", "SELL"],
        "message": "Could you clarify which action you want to take?"
    }

    response = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": "integration_002",
            "message": "I want to buy or sell a franchise"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "clarification_required"
    assert data["matched_intents"] == ["BUY", "SELL"]


def test_empty_message_rejected():

    response = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": "integration_003",
            "message": ""
        }
    )

    assert response.status_code == 422


# def test_missing_conversation_id_rejected():

#     response = client.post(
#         "/api/v1/chat",
#         json={
#             "message": "I want to buy a franchise"
#         }
#     )

#     assert response.status_code == 422



@patch(
    "app.api.routes.chat.process_authenticated_client_message"
)
def test_first_anonymous_message_without_conversation_id(mock_process):

    mock_process.return_value = {
        "status": "matched",
        "entity": "franchise",
        "intent": "BUY",
        "action": "franchise_buy",
        "conversation_id": "new-conversation-id",
        "visitor_session_token": "new-visitor-token"
    }

    response = client.post(
        "/api/v1/chat",
        json={
            "message": "I want to buy a franchise"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["conversation_id"] == "new-conversation-id"
    assert data["visitor_session_token"] == "new-visitor-token"
    assert data["status"] == "matched"


    
@patch(
    "app.api.routes.chat.process_authenticated_client_message"
)
def test_service_validation_error(mock_process):

    mock_process.side_effect = ValueError("Invalid conversation")

    response = client.post(
        "/api/v1/chat",
        json={
            "conversation_id": "integration_004",
            "message": "Hello"
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid conversation"







def test_registered_user_conversation_history():

    with patch(
        "app.api.routes.chat.resolve_identity_and_conversation"
    ) as mock_identity, patch(
        "app.api.routes.chat.get_conversation_history"
    ) as mock_history:

        mock_identity.return_value = {
            "client_id": "11111111-1111-1111-1111-111111111111",
            "user_id": "33333333-3333-3333-3333-333333333333",
            "visitor_id": None,
        }

        mock_history.return_value = [
            SimpleNamespace(
                messageId="message-001",
                role="USER",
                messageType="TEXT",
                content="Hello",
                createdAt=datetime(2026, 11, 26, 10, 0, 0),
            ),
            SimpleNamespace(
                messageId="message-002",
                role="ASSISTANT",
                messageType="TEXT",
                content="How can I help?",
                createdAt=datetime(2026, 11, 26, 10, 0, 1),
            ),
        ]

        response = client.get(
            "/api/v1/conversations/conversation-001/messages",
            params={"external_user_id": "customer-123"},
        )

        assert response.status_code == 200

        data = response.json()

        assert len(data["messages"]) == 2
        assert data["messages"][0]["content"] == "Hello"
        assert data["messages"][1]["content"] == "How can I help?"

        mock_identity.assert_called_once()
        assert mock_identity.call_args.kwargs[
            "allow_closed_conversation"
        ] is True


def test_visitor_conversation_history():

    with patch(
        "app.api.routes.chat.resolve_identity_and_conversation"
    ) as mock_identity, patch(
        "app.api.routes.chat.get_conversation_history"
    ) as mock_history:

        mock_identity.return_value = {
            "client_id": "11111111-1111-1111-1111-111111111111",
            "user_id": None,
            "visitor_id": "44444444-4444-4444-4444-444444444444",
        }

        mock_history.return_value = []

        response = client.get(
            "/api/v1/conversations/conversation-002/messages",
            headers={
                "X-Visitor-Session-Token": "valid-visitor-token"
            },
        )

        assert response.status_code == 200
        assert response.json()["messages"] == []

        assert mock_identity.call_args.kwargs[
            "visitor_session_token"
        ] == "valid-visitor-token"


def test_history_rejects_wrong_conversation_owner():

    with patch(
        "app.api.routes.chat.resolve_identity_and_conversation"
    ) as mock_identity:

        mock_identity.side_effect = ValueError(
            "Conversation not found for this identity"
        )

        response = client.get(
            "/api/v1/conversations/conversation-003/messages",
            params={"external_user_id": "wrong-customer"},
        )

        assert response.status_code == 404

        assert response.json()["detail"] == (
            "Conversation not found for this identity"
        )
