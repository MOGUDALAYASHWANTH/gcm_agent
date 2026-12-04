
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from app.services.conversation.client_conversation_service import (
    process_authenticated_client_message
)


@pytest.fixture
def authenticated_client():
    return {
        "client_id": str(uuid4()),
        "client_name": "bizworldusa",
        "feature_id": 2
    }


@pytest.fixture
def mock_db():
    return MagicMock()


@pytest.fixture
def mock_identity():
    conversation = MagicMock()
    conversation.conversationId = uuid4()

    return {
        "client_id": uuid4(),
        "user_id": None,
        "visitor_id": uuid4(),
        "conversation": conversation,
        "conversation_id": str(conversation.conversationId),
        "visitor_session_token": "test-visitor-token"
    }


@patch(
    "app.services.conversation.client_conversation_service.resolve_identity_and_conversation"
)
@patch(
    "app.services.conversation.client_conversation_service.process_conversation_message"
)
@patch(
    "app.services.conversation.client_conversation_service.load_client_config"
)
def test_authenticated_client_processing(
    mock_load_config,
    mock_process,
    mock_resolve_identity,
    authenticated_client,
    mock_db,
    mock_identity
):
    mock_load_config.return_value = {"client": "bizworldusa"}
    mock_process.return_value = {
        "status": "matched",
        "entity": "franchise",
        "intent": "BUY",
        "action": "franchise_buy"
    }
    mock_resolve_identity.return_value = mock_identity

    result = process_authenticated_client_message(
        authenticated_client=authenticated_client,
        conversation_id=None,
        user_message="I want to buy a franchise",
        db=mock_db
    )

    mock_resolve_identity.assert_called_once()
    mock_load_config.assert_called_once_with("bizworldusa")

    # mock_process.assert_called_once_with(
    #     client_name="bizworldusa",
    #     conversation_id=mock_identity["conversation_id"],
    #     user_message="I want to buy a franchise",
    #     config={"client": "bizworldusa"}
    # )


    mock_process.assert_called_once_with(
        client_name="bizworldusa",
        conversation_id=mock_identity["conversation_id"],
        user_message="I want to buy a franchise",
        config={"client": "bizworldusa"},
        db=mock_db,
        client_id=mock_identity["client_id"]
    )

    assert result["status"] == "matched"
    assert result["action"] == "franchise_buy"
    assert result["conversation_id"] == mock_identity["conversation_id"]
    assert result["visitor_session_token"] == "test-visitor-token"

    assert mock_db.add.call_count == 1
    mock_db.commit.assert_called_once()


@patch(
    "app.services.conversation.client_conversation_service.resolve_identity_and_conversation"
)
@patch(
    "app.services.conversation.client_conversation_service.load_client_config"
)
@patch(
    "app.services.conversation.client_conversation_service.process_conversation_message"
)
def test_different_client_loads_different_configuration(
    mock_process,
    mock_load_config,
    mock_resolve_identity,
    mock_db,
    mock_identity
):
    mock_load_config.return_value = {"client": "rlsalliance"}
    mock_process.return_value = {"status": "matched"}
    mock_resolve_identity.return_value = mock_identity

    client = {
        "client_id": str(uuid4()),
        "client_name": "rlsalliance",
        "feature_id": 2
    }

    process_authenticated_client_message(
        authenticated_client=client,
        conversation_id=None,
        user_message="Find commercial property",
        db=mock_db
    )

    mock_load_config.assert_called_once_with("rlsalliance")


def test_missing_authenticated_client(mock_db):
    with pytest.raises(ValueError, match="Invalid authenticated client"):
        process_authenticated_client_message(
            authenticated_client=None,
            conversation_id=None,
            user_message="Hello",
            db=mock_db
        )

    mock_db.commit.assert_not_called()


def test_missing_client_name(mock_db):
    with pytest.raises(ValueError, match="client name is missing"):
        process_authenticated_client_message(
            authenticated_client={"client_id": str(uuid4())},
            conversation_id=None,
            user_message="Hello",
            db=mock_db
        )

    mock_db.commit.assert_not_called()


def test_empty_message(authenticated_client, mock_db):
    with pytest.raises(ValueError, match="cannot be empty"):
        process_authenticated_client_message(
            authenticated_client=authenticated_client,
            conversation_id=None,
            user_message="",
            db=mock_db
        )

    mock_db.commit.assert_not_called()
