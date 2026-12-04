
import pytest

from app.services.intelligence.config_loader import load_client_config
from app.services.intelligence.clarification_handler import (
    resolve_intent_clarification
)


@pytest.fixture
def config():
    return load_client_config("bizworldusa")


def test_resolve_buy(config):
    result = resolve_intent_clarification(
        "I want to buy one",
        "franchise",
        config
    )

    assert result["status"] == "matched"
    assert result["intent"] == "BUY"
    assert result["action"] == "franchise_buy"


def test_resolve_sell(config):
    result = resolve_intent_clarification(
        "I want to sell it",
        "franchise",
        config
    )

    assert result["status"] == "matched"
    assert result["intent"] == "SELL"


def test_unrecognized_reply(config):
    result = resolve_intent_clarification(
        "I am not sure",
        "franchise",
        config
    )

    assert result["status"] == "clarification_required"


def test_multiple_intents(config):
    result = resolve_intent_clarification(
        "I want to buy or sell",
        "franchise",
        config
    )

    assert result["status"] == "clarification_required"


def test_unknown_entity(config):
    result = resolve_intent_clarification(
        "Buy one",
        "unknown_entity",
        config
    )

    assert result["status"] == "entity_not_found"
