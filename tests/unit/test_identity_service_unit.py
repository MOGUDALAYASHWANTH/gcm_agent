
import uuid

import pytest
from unittest.mock import MagicMock

from app.models import (
    User,
    Visitor,
    VisitorSession,
    Conversation,
)

from app.services.identity.identity_service import (
    resolve_identity_and_conversation,
)


@pytest.fixture
def db():
    session = MagicMock()

    pending_objects = []

    def mock_add(instance):
        pending_objects.append(instance)

    def mock_flush():
        # Simulate SQL Server generating UUID primary keys.
        for instance in pending_objects:
            if isinstance(instance, User) and instance.userId is None:
                instance.userId = uuid.uuid4()

            elif isinstance(instance, Visitor) and instance.visitorId is None:
                instance.visitorId = uuid.uuid4()

            elif (
                isinstance(instance, VisitorSession)
                and instance.sessionId is None
            ):
                instance.sessionId = uuid.uuid4()

            elif (
                isinstance(instance, Conversation)
                and instance.conversationId is None
            ):
                instance.conversationId = uuid.uuid4()

        pending_objects.clear()

    session.add.side_effect = mock_add
    session.flush.side_effect = mock_flush

    return session


@pytest.fixture
def authenticated_client():
    return {
        "client_id": uuid.uuid4(),
        "client_name": "BizworldUSA",
    }


def test_create_anonymous_visitor(db, authenticated_client):

    result = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
    )

    assert result["visitor_id"] is not None
    assert result["user_id"] is None
    assert result["conversation_id"] is not None
    assert result["visitor_session_token"] is not None

    assert db.add.call_count == 3
    assert db.flush.call_count == 3


def test_create_registered_user(db, authenticated_client):

    db.scalar.return_value = None

    result = resolve_identity_and_conversation(
        db=db,
        authenticated_client=authenticated_client,
        external_user_id="CLIENT-USER-123",
    )

    assert result["user_id"] is not None
    assert result["visitor_id"] is None
    assert result["conversation_id"] is not None
    assert result["visitor_session_token"] is None

    assert db.add.call_count == 2


def test_reject_both_identity_types(db, authenticated_client):

    with pytest.raises(ValueError):
        resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            external_user_id="USER-123",
            visitor_session_token="sample-token",
        )


def test_reject_conversation_without_identity(
    db,
    authenticated_client,
):

    with pytest.raises(ValueError):
        resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            conversation_id=str(uuid.uuid4()),
        )


def test_reject_invalid_conversation_id(db, authenticated_client):

    with pytest.raises(ValueError):
        resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            conversation_id="invalid-id",
            external_user_id="USER-123",
        )


def test_reject_invalid_source_channel(db, authenticated_client):

    with pytest.raises(ValueError):
        resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            source_channel="EMAIL",
        )
