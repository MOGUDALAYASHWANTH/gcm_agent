
import json
import uuid
from unittest.mock import MagicMock

import pytest

from app.models import ConversationContext
from app.services.conversation.conversation_state import ConversationState

from app.services.conversation.conversation_context_service import (
    get_persistent_state,
    save_persistent_state,
    clear_persistent_state,
)


@pytest.fixture
def identifiers():
    return {
        "client_id": uuid.uuid4(),
        "conversation_id": str(uuid.uuid4()),
    }


@pytest.fixture
def mock_db():
    return MagicMock()


def test_get_persistent_state_not_found(mock_db, identifiers):
    mock_db.scalar.return_value = None

    result = get_persistent_state(
        mock_db,
        identifiers["client_id"],
        "bizworldusa",
        identifiers["conversation_id"],
    )

    assert result is None


def test_get_persistent_state_success(mock_db, identifiers):
    context = MagicMock(spec=ConversationContext)
    context.pendingClarification = "intent"
    context.entity = "franchise"
    context.matchedIntentsJson = json.dumps(["BUY", "SELL"])
    context.originalMessage = "I want to buy or sell a franchise"

    mock_db.scalar.return_value = context

    result = get_persistent_state(
        mock_db,
        identifiers["client_id"],
        "bizworldusa",
        identifiers["conversation_id"],
    )

    assert isinstance(result, ConversationState)
    assert result.client_name == "bizworldusa"
    assert result.pending_clarification == "intent"
    assert result.entity == "franchise"
    assert result.matched_intents == ["BUY", "SELL"]
    assert result.original_message == context.originalMessage


def test_get_persistent_state_invalid_json(mock_db, identifiers):
    context = MagicMock(spec=ConversationContext)
    context.pendingClarification = "intent"
    context.entity = "franchise"
    context.matchedIntentsJson = "invalid-json"
    context.originalMessage = "I want a franchise"

    mock_db.scalar.return_value = context

    result = get_persistent_state(
        mock_db,
        identifiers["client_id"],
        "bizworldusa",
        identifiers["conversation_id"],
    )

    assert result.matched_intents == []


def test_save_persistent_state_insert(mock_db, identifiers):
    mock_db.scalar.return_value = None

    state = ConversationState(
        client_name="bizworldusa",
        conversation_id=identifiers["conversation_id"],
        pending_clarification="intent",
        entity="franchise",
        matched_intents=["BUY", "SELL"],
        original_message="I want to buy or sell a franchise",
    )

    save_persistent_state(
        mock_db,
        identifiers["client_id"],
        state,
    )

    mock_db.add.assert_called_once()

    saved_context = mock_db.add.call_args.args[0]

    assert isinstance(saved_context, ConversationContext)
    assert saved_context.clientId == identifiers["client_id"]
    assert saved_context.pendingClarification == "intent"
    assert saved_context.entity == "franchise"
    assert json.loads(saved_context.matchedIntentsJson) == ["BUY", "SELL"]

    mock_db.flush.assert_called_once()


def test_save_persistent_state_update(mock_db, identifiers):
    context = MagicMock(spec=ConversationContext)
    mock_db.scalar.return_value = context

    state = ConversationState(
        client_name="bizworldusa",
        conversation_id=identifiers["conversation_id"],
        pending_clarification="intent",
        entity="franchise",
        matched_intents=["BUY"],
        original_message="I want to buy a franchise",
    )

    save_persistent_state(
        mock_db,
        identifiers["client_id"],
        state,
    )

    assert context.pendingClarification == "intent"
    assert context.entity == "franchise"
    assert json.loads(context.matchedIntentsJson) == ["BUY"]
    assert context.originalMessage == "I want to buy a franchise"

    mock_db.add.assert_not_called()
    mock_db.flush.assert_called_once()


def test_clear_persistent_state(mock_db, identifiers):
    context = MagicMock(spec=ConversationContext)
    mock_db.scalar.return_value = context

    clear_persistent_state(
        mock_db,
        identifiers["client_id"],
        identifiers["conversation_id"],
    )

    mock_db.delete.assert_called_once_with(context)
    mock_db.flush.assert_called_once()


def test_invalid_conversation_id(mock_db, identifiers):
    with pytest.raises(ValueError, match="Invalid conversation ID"):
        get_persistent_state(
            mock_db,
            identifiers["client_id"],
            "bizworldusa",
            "invalid-id",
        )

    mock_db.scalar.assert_not_called()
