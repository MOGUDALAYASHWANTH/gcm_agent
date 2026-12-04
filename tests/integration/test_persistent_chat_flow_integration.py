
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import (
    Conversation,
    ConversationContext,
    Message,
    Visitor,
    VisitorSession,
)
from app.services.conversation.client_conversation_service import (
    process_authenticated_client_message,
)


def get_active_client_id(db):
    from sqlalchemy import text

    return db.execute(
        text("""
            SELECT TOP 1 clientId
            FROM dbo.Clients
            WHERE isActive = 1
        """)
    ).scalar_one()


def test_clarification_survives_separate_requests():

    db = SessionLocal()
    conversation_id = None

    try:
        client_id = get_active_client_id(db)

        authenticated_client = {
            "client_id": str(client_id),
            "client_name": "bizworldusa",
        }

        # Request 1: Start an anonymous conversation.
        first = process_authenticated_client_message(
            authenticated_client=authenticated_client,
            conversation_id=None,
            user_message="I want a franchise",
            db=db,
        )

        assert first["status"] == "intent_not_found"

        conversation_id = first["conversation_id"]
        visitor_token = first["visitor_session_token"]

        assert conversation_id
        assert visitor_token

        # Verify that clarification was persisted in SQL Server.
        context = db.scalar(
            select(ConversationContext).where(
                ConversationContext.clientId == client_id,
                ConversationContext.conversationId
                == __import__("uuid").UUID(conversation_id),
            )
        )

        assert context is not None
        assert context.pendingClarification == "intent"
        assert context.entity == "franchise"

        # Request 2: Continue using the same visitor session.
        second = process_authenticated_client_message(
            authenticated_client=authenticated_client,
            conversation_id=conversation_id,
            user_message="I want to buy one",
            visitor_session_token=visitor_token,
            db=db,
        )

        assert second["status"] == "matched"
        assert second["entity"] == "franchise"
        assert second["intent"] == "BUY"
        assert second["action"] == "franchise_buy"

        # Clarification context should now be cleared.
        remaining_context = db.scalar(
            select(ConversationContext).where(
                ConversationContext.clientId == client_id,
                ConversationContext.conversationId
                == __import__("uuid").UUID(conversation_id),
            )
        )

        assert remaining_context is None

    finally:
        # Remove temporary integration-test records.
        if conversation_id is not None:
            from uuid import UUID

            conversation_uuid = UUID(conversation_id)

            conversation = db.scalar(
                select(Conversation).where(
                    Conversation.conversationId == conversation_uuid
                )
            )

            if conversation is not None:
                visitor_id = conversation.visitorId

                db.query(Message).filter(
                    Message.clientId == conversation.clientId,
                    Message.conversationId == conversation_uuid,
                ).delete(synchronize_session=False)

                db.query(ConversationContext).filter(
                    ConversationContext.clientId == conversation.clientId,
                    ConversationContext.conversationId == conversation_uuid,
                ).delete(synchronize_session=False)

                db.delete(conversation)
                db.flush()

                if visitor_id is not None:
                    db.query(VisitorSession).filter(
                        VisitorSession.clientId == conversation.clientId,
                        VisitorSession.visitorId == visitor_id,
                    ).delete(synchronize_session=False)

                    visitor = db.scalar(
                        select(Visitor).where(
                            Visitor.clientId == conversation.clientId,
                            Visitor.visitorId == visitor_id,
                        )
                    )

                    if visitor is not None:
                        db.delete(visitor)

                db.commit()

        db.close()
