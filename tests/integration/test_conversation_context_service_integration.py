
import uuid

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import Conversation, ConversationContext

from app.services.conversation.conversation_state import ConversationState

from app.services.conversation.conversation_context_service import (
    get_persistent_state,
    save_persistent_state,
    clear_persistent_state,
)


def get_active_client_id(db):
    from sqlalchemy import text

    result = db.execute(
        text("""
            SELECT TOP 1 clientId
            FROM dbo.Clients
            WHERE isActive = 1
        """)
    ).scalar_one_or_none()

    assert result is not None, "No active client found in dbo.Clients"

    return result


def test_persistent_context_with_sql_server():

    db = SessionLocal()

    try:
        client_id = get_active_client_id(db)

        # Create a test conversation.
        conversation = Conversation(
            clientId=client_id,
            visitorId=uuid.uuid4(),
            sourceChannel="TEXT",
            status="ACTIVE",
        )

        # Use a real visitor belonging to this client.
        from app.models import Visitor

        visitor = Visitor(clientId=client_id)
        db.add(visitor)
        db.flush()

        conversation.visitorId = visitor.visitorId
        db.add(conversation)
        db.flush()

        conversation_id = str(conversation.conversationId)

        # Save pending clarification context.
        state = ConversationState(
            client_name="integration_test",
            conversation_id=conversation_id,
            pending_clarification="intent",
            entity="franchise",
            matched_intents=["BUY", "SELL"],
            original_message="I want to buy or sell a franchise",
        )

        save_persistent_state(db, client_id, state)
        db.commit()

        # Retrieve the saved context.
        retrieved = get_persistent_state(
            db,
            client_id,
            "integration_test",
            conversation_id,
        )

        assert retrieved is not None
        assert retrieved.pending_clarification == "intent"
        assert retrieved.entity == "franchise"
        assert retrieved.matched_intents == ["BUY", "SELL"]

        # Update the context.
        updated_state = ConversationState(
            client_name="integration_test",
            conversation_id=conversation_id,
            pending_clarification="intent",
            entity="franchise",
            matched_intents=["BUY"],
            original_message="I want to buy a franchise",
        )

        save_persistent_state(db, client_id, updated_state)
        db.commit()

        updated = get_persistent_state(
            db,
            client_id,
            "integration_test",
            conversation_id,
        )

        assert updated.matched_intents == ["BUY"]

        # Delete context and verify it is gone.
        clear_persistent_state(db, client_id, conversation_id)
        db.commit()

        assert get_persistent_state(
            db,
            client_id,
            "integration_test",
            conversation_id,
        ) is None

    finally:
        db.rollback()

        # Clean up the test conversation and visitor.
        if "conversation" in locals() and conversation.conversationId:
            db.execute(
                select(Conversation).where(
                    Conversation.conversationId == conversation.conversationId
                )
            )
            db.delete(conversation)

        if "visitor" in locals() and visitor.visitorId:
            db.delete(visitor)

        db.commit()
        db.close()
