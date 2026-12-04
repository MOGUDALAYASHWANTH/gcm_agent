
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.services.conversation.conversation_history_service import (
    get_conversation_history,
)


CLIENT_ID = "11111111-1111-1111-1111-111111111111"
CONVERSATION_ID = "22222222-2222-2222-2222-222222222222"
USER_ID = "33333333-3333-3333-3333-333333333333"
VISITOR_ID = "44444444-4444-4444-4444-444444444444"


def make_db(conversation, messages=None):
    db = MagicMock()

    conversation_result = MagicMock()
    conversation_result.scalar_one_or_none.return_value = conversation

    messages_result = MagicMock()
    messages_result.scalars.return_value.all.return_value = (
        messages if messages is not None else []
    )

    db.execute.side_effect = [
        conversation_result,
        messages_result,
    ]

    return db


def test_registered_user_can_retrieve_history():
    messages = [
        SimpleNamespace(content="Hello"),
        SimpleNamespace(content="I need help"),
    ]

    db = make_db(
        conversation=SimpleNamespace(),
        messages=messages,
    )

    result = get_conversation_history(
        db=db,
        client_id=CLIENT_ID,
        conversation_id=CONVERSATION_ID,
        user_id=USER_ID,
    )

    assert result == messages
    assert db.execute.call_count == 2


def test_visitor_can_retrieve_history():
    messages = [SimpleNamespace(content="Hello")]

    db = make_db(
        conversation=SimpleNamespace(),
        messages=messages,
    )

    result = get_conversation_history(
        db=db,
        client_id=CLIENT_ID,
        conversation_id=CONVERSATION_ID,
        visitor_id=VISITOR_ID,
    )

    assert result == messages
    assert db.execute.call_count == 2


def test_unknown_conversation_is_rejected():
    db = make_db(conversation=None)

    with pytest.raises(ValueError, match="Conversation not found"):
        get_conversation_history(
            db=db,
            client_id=CLIENT_ID,
            conversation_id=CONVERSATION_ID,
            user_id=USER_ID,
        )

    assert db.execute.call_count == 1


def test_missing_identity_is_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="exactly one"):
        get_conversation_history(
            db=db,
            client_id=CLIENT_ID,
            conversation_id=CONVERSATION_ID,
        )

    db.execute.assert_not_called()


def test_both_identity_types_are_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="exactly one"):
        get_conversation_history(
            db=db,
            client_id=CLIENT_ID,
            conversation_id=CONVERSATION_ID,
            user_id=USER_ID,
            visitor_id=VISITOR_ID,
        )

    db.execute.assert_not_called()


def test_invalid_conversation_id_is_rejected():
    db = MagicMock()

    with pytest.raises(ValueError, match="Invalid identity"):
        get_conversation_history(
            db=db,
            client_id=CLIENT_ID,
            conversation_id="invalid-id",
            user_id=USER_ID,
        )

    db.execute.assert_not_called()


@pytest.mark.parametrize("limit", [0, -1, 101, True])
def test_invalid_limit_is_rejected(limit):
    db = MagicMock()

    with pytest.raises(ValueError, match="Limit must be"):
        get_conversation_history(
            db=db,
            client_id=CLIENT_ID,
            conversation_id=CONVERSATION_ID,
            user_id=USER_ID,
            limit=limit,
        )

    db.execute.assert_not_called()


def test_empty_history_returns_empty_list():
    db = make_db(conversation=SimpleNamespace(), messages=[])

    result = get_conversation_history(
        db=db,
        client_id=CLIENT_ID,
        conversation_id=CONVERSATION_ID,
        user_id=USER_ID,
    )

    assert result == []
