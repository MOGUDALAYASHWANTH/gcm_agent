
import uuid
from unittest.mock import MagicMock

import pytest

from app.services.intelligence.config_loader import load_client_config
from app.services.conversation.conversation_service import (
    process_conversation_message,
)
from app.services.conversation.conversation_state import ConversationState


@pytest.fixture
def config():
    return load_client_config("bizworldusa")


@pytest.fixture
def conversation_context(monkeypatch):
    """Simulate persistent context storage for unit tests."""

    db = MagicMock()
    client_id = uuid.uuid4()
    stored_states = {}

    def get_state(db, client_id, client_name, conversation_id):
        return stored_states.get((str(client_id), conversation_id))

    def save_state(db, client_id, state):
        stored_states[(str(client_id), state.conversation_id)] = state

    def clear_state(db, client_id, conversation_id):
        stored_states.pop((str(client_id), conversation_id), None)

    monkeypatch.setattr(
        "app.services.conversation.conversation_service.get_persistent_state",
        get_state,
    )
    monkeypatch.setattr(
        "app.services.conversation.conversation_service.save_persistent_state",
        save_state,
    )
    monkeypatch.setattr(
        "app.services.conversation.conversation_service.clear_persistent_state",
        clear_state,
    )

    def process(message, config):
        return process_conversation_message(
            client_name="bizworldusa",
            conversation_id="test_conversation",
            user_message=message,
            config=config,
            db=db,
            client_id=client_id,
        )

    return {
        "process": process,
        "db": db,
        "client_id": client_id,
        "stored_states": stored_states,
    }


def test_complete_buy_conversation(config, conversation_context):
    process = conversation_context["process"]

    first = process("I want a franchise", config)

    assert first["status"] == "intent_not_found"

    second = process("I want to buy one", config)

    assert second["status"] == "matched"
    assert second["entity"] == "franchise"
    assert second["intent"] == "BUY"
    assert second["action"] == "franchise_buy"
    assert second["needs_location"] is True
    pending = next(iter(conversation_context["stored_states"].values()))
    assert pending.pending_clarification == "search_location"


def test_complete_sell_conversation(config, conversation_context):
    process = conversation_context["process"]

    process("I have a franchise", config)

    result = process("I want to sell it", config)

    # The SELL intent exists in configuration but no SELL handler is registered.
    assert result["status"] == "action_not_supported"


def test_conflicting_intents_then_clarification(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process(
        "I want to buy or sell a franchise",
        config,
    )

    assert first["status"] == "clarification_required"

    second = process("I want to buy", config)

    assert second["status"] == "matched"
    assert second["intent"] == "BUY"

    pending = next(iter(conversation_context["stored_states"].values()))
    assert pending.pending_clarification == "search_location"


def test_unrecognized_clarification_reply(config, conversation_context):
    process = conversation_context["process"]

    process("I want a franchise", config)

    result = process("I am not sure", config)

    assert result["status"] == "clarification_required"

    # Pending clarification should remain available.
    assert conversation_context["stored_states"]


def test_direct_request_without_clarification(config, conversation_context):
    result = conversation_context["process"](
        "I want to buy a franchise",
        config,
    )

    assert result["status"] == "matched"
    assert result["intent"] == "BUY"


def test_new_business_request_supersedes_pending_location(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process("I want to buy a gas station", config)
    assert first["needs_location"] is True
    assert next(iter(conversation_context["stored_states"].values())).entity == "gas_station"

    second = process("I am looking for a franchise", config)

    assert second["status"] == "matched"
    assert second["entity"] == "franchise"
    assert second["intent"] == "LOOK"
    assert second["action"] == "franchise_look"
    assert second["needs_location"] is True

    # The old gas-station clarification is replaced with the franchise one.
    pending = next(iter(conversation_context["stored_states"].values()))
    assert pending.entity == "franchise"
    assert pending.matched_intents == ["LOOK"]


def test_location_reply_completes_pending_search(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process("I want to buy a gas station", config)
    assert first["needs_location"] is True

    second = process("California", config)

    assert second["status"] == "matched"
    assert second["entity"] == "gas_station"
    assert second["intent"] == "BUY"
    assert second["location"] == "California"
    assert second["needs_location"] is False
    assert conversation_context["stored_states"] == {}



def test_new_request_supersedes_pending_franchise_location(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process("I want to look for a franchise", config)
    assert first["needs_location"] is True
    pending = next(iter(conversation_context["stored_states"].values()))
    assert pending.entity == "franchise"

    second = process("I want to buy a gas station", config)

    assert second["status"] == "matched"
    assert second["entity"] == "gas_station"
    assert second["intent"] == "BUY"
    assert second["needs_location"] is True

    pending = next(iter(conversation_context["stored_states"].values()))
    assert pending.entity == "gas_station"
    assert pending.matched_intents == ["BUY"]


def test_unsupported_new_request_is_not_used_as_location(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process("I want to look for a franchise", config)
    assert first["needs_location"] is True

    second = process("Can you help me find a restaurant?", config)

    assert second["status"] != "matched" or second.get("entity") != "franchise"
    assert second.get("location") is None
    # The pending franchise clarification is cleared because the visitor
    # changed to a different, unsupported request.
    assert conversation_context["stored_states"] == {}


def test_general_question_is_not_used_as_location(
    config,
    conversation_context,
):
    process = conversation_context["process"]

    first = process("I want to buy a gas station", config)
    assert first["needs_location"] is True

    second = process("What is the process for buying a business?", config)

    assert second.get("location") is None
    assert conversation_context["stored_states"] == {}


def test_direct_request_location_is_passed_to_action(config, conversation_context):
    result = conversation_context["process"](
        "I want to buy a gas station in Houston", config
    )
    assert result["status"] == "matched"
    assert result["entity"] == "gas_station"
    assert result["intent"] == "BUY"
    assert result["location"] == "Houston"
    assert result["needs_location"] is False


def test_franchise_for_sale_dallas_executes_buy_action(config, conversation_context):
    result = conversation_context["process"](
        "Show me a franchise for sale in Dallas", config
    )
    assert result["status"] == "matched"
    assert result["entity"] == "franchise"
    assert result["intent"] == "BUY"
    assert result["location"] == "Dallas"
    assert result["total_count"] == 1


def test_search_uses_location_and_price_filter(config, conversation_context):
    result = conversation_context["process"](
        "Show me a franchise for sale in Dallas under $400k", config
    )
    assert result["status"] == "matched"
    assert result["entity"] == "franchise"
    assert result["intent"] == "BUY"
    assert result["location"] == "Dallas"
    assert result["total_count"] == 1
    assert result["parameters"]["price_max"] == 400000
