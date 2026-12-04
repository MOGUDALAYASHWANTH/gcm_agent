from app.models import (
    User,
    Visitor,
    VisitorSession,
    Conversation,
    Message,
    VoiceInteraction,
)


def test_all_models_use_gcm_agent_schema():
    models = [
        User,
        Visitor,
        VisitorSession,
        Conversation,
        Message,
        VoiceInteraction,
    ]

    for model in models:
        assert model.__table__.schema == "gcm_agent"


def test_all_model_tables_registered():
    expected_tables = {
        "Users",
        "Visitors",
        "VisitorSessions",
        "Conversations",
        "Messages",
        "VoiceInteractions",
    }

    from app.database.base import Base

    registered_tables = {
        table.name
        for table in Base.metadata.tables.values()
        if table.schema == "gcm_agent"
    }

    assert expected_tables.issubset(registered_tables)


def test_voice_interaction_has_required_columns():
    columns = set(VoiceInteraction.__table__.columns.keys())

    expected = {
        "voiceInteractionId",
        "clientId",
        "conversationId",
        "messageId",
        "audioFileReference",
        "transcriptionText",
        "languageCode",
        "processingStatus",
        "processingDurationMs",
        "createdAt",
    }

    assert expected.issubset(columns)


def test_conversation_has_user_and_visitor_identity():
    columns = set(Conversation.__table__.columns.keys())

    assert "userId" in columns
    assert "visitorId" in columns