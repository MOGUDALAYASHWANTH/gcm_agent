
import pytest

from app.services.intelligence.config_loader import load_client_config
from app.services.intelligence.matching_engine import process_user_input


@pytest.fixture
def config():
    return load_client_config("bizworldusa")


def test_buy_franchise(config):
    result = process_user_input("I want to buy a franchise", config)

    assert result["status"] == "matched"
    assert result["entity"] == "franchise"
    assert result["intent"] == "BUY"
    assert result["action"] == "franchise_buy"


def test_sell_franchise(config):
    result = process_user_input("I am selling a franchise", config)

    assert result["status"] == "matched"
    assert result["intent"] == "SELL"
    assert result["action"] == "franchise_sell"


def test_conflicting_intents(config):
    result = process_user_input("I want to buy or sell a franchise", config)

    assert result["status"] == "clarification_required"
    assert set(result["matched_intents"]) == {"BUY", "SELL"}


def test_entity_without_intent(config):
    result = process_user_input("I have a franchise", config)

    assert result["status"] == "intent_not_found"
    assert result["entity"] == "franchise"


def test_unknown_entity(config):
    result = process_user_input("I want something", config)

    assert result["status"] == "entity_not_found"


def test_multiple_entities(config):
    result = process_user_input(
        "I need a franchise and commercial property",
        config
    )

    assert result["status"] == "multiple_entities"


def test_natural_phrase_for_sale_resolves_to_buy(config):
    result = process_user_input("Show me a franchise for sale in Dallas", config)
    assert result["status"] == "matched"
    assert result["entity"] == "franchise"
    assert result["intent"] == "BUY"
    assert result["action"] == "franchise_buy"
    assert result["parameters"]["location"] == "Dallas"


def test_buy_gas_station_extracts_location(config):
    result = process_user_input("I want to purchase a petrol station in Houston", config)
    assert result["status"] == "matched"
    assert result["entity"] == "gas_station"
    assert result["intent"] == "BUY"
    assert result["parameters"]["location"] == "Houston"


def test_more_specific_buy_action_beats_generic_find(config):
    result = process_user_input("Find a gas station to buy in Houston", config)
    assert result["status"] == "matched"
    assert result["intent"] == "BUY"


def test_explicit_buy_or_sell_still_clarifies(config):
    result = process_user_input("I want to buy or sell a franchise", config)
    assert result["status"] == "clarification_required"
    assert set(result["matched_intents"]) == {"BUY", "SELL"}


def test_additional_filter_does_not_create_false_intent_conflict(config):
    result = process_user_input(
        "Show me a franchise for sale in Dallas and under $500k", config
    )
    assert result["status"] == "matched"
    assert result["intent"] == "BUY"
    assert result["parameters"]["location"] == "Dallas"
    assert result["parameters"]["price_max_text"] == "$500k"


def test_informal_buy_request_with_typo_still_matches_keywords(config):
    result = process_user_input("I want t buy gas station in Dallas", config)
    assert result["status"] == "matched"
    assert result["entity"] == "gas_station"
    assert result["intent"] == "BUY"
    assert result["parameters"]["location"] == "Dallas"
