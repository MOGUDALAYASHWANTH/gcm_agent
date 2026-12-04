
from app.services.conversation.conversation_state import ConversationState


def test_create_conversation_state():
    state = ConversationState(
        client_name="bizworldusa",
        conversation_id="conversation_001",
        pending_clarification="intent",
        entity="franchise",
        matched_intents=["BUY", "SELL"],
        original_message="I want to buy or sell a franchise",
    )

    assert state.client_name == "bizworldusa"
    assert state.conversation_id == "conversation_001"
    assert state.pending_clarification == "intent"
    assert state.entity == "franchise"
    assert state.matched_intents == ["BUY", "SELL"]


def test_conversation_state_default_values():
    state = ConversationState(
        client_name="bizworldusa",
        conversation_id="conversation_002",
    )

    assert state.pending_clarification is None
    assert state.entity is None
    assert state.matched_intents == []
    assert state.original_message is None
