from app.models.conversation_context import ConversationContext


def test_context_table_name():
    assert ConversationContext.__tablename__ == "ConversationContext"


def test_context_schema():
    assert ConversationContext.__table__.schema == "gcm_agent"


def test_context_columns():
    expected = {
        "contextId",
        "clientId",
        "conversationId",
        "pendingClarification",
        "entity",
        "matchedIntentsJson",
        "originalMessage",
        "createdAt",
        "updatedAt",
    }

    actual = set(ConversationContext.__table__.columns.keys())

    assert expected.issubset(actual)