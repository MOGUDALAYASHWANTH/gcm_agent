
import pytest

from app.services.intelligence.config_loader import load_client_config
from app.services.intelligence.text_normalizer import normalize_text
from app.services.intelligence.intent_matcher import match_intents


@pytest.fixture
def config():
    return load_client_config("bizworldusa")


def test_look_intent(config):
    text = normalize_text("I am looking for a franchise")

    result = match_intents(text, "franchise", config)

    assert result == ["LOOK"]


def test_buy_intent(config):
    text = normalize_text("I want to buy a franchise")

    result = match_intents(text, "franchise", config)

    assert result == ["BUY"]


def test_sell_intent(config):
    text = normalize_text("I am selling my franchise")

    result = match_intents(text, "franchise", config)

    assert result == ["SELL"]


def test_multiple_intents(config):
    text = normalize_text("I want to buy or sell a franchise")

    result = match_intents(text, "franchise", config)

    assert set(result) == {"BUY", "SELL"}


def test_unknown_intent(config):
    text = normalize_text("I have a franchise")

    result = match_intents(text, "franchise", config)

    assert result == []


def test_unknown_entity(config):
    text = normalize_text("I want to buy something")

    result = match_intents(text, "unknown_entity", config)

    assert result == []



def test_negated_buy_intent(config):
    text = normalize_text("I don't want to buy a franchise")

    result = match_intents(text, "franchise", config)

    assert "BUY" not in result


def test_negated_sell_intent(config):
    text = normalize_text("I am not interested in selling a franchise")

    result = match_intents(text, "franchise", config)

    assert "SELL" not in result


def test_contrast_with_positive_intent(config):
    text = normalize_text(
        "I don't want to buy, but I want to sell a franchise"
    )

    result = match_intents(text, "franchise", config)

    assert result == ["SELL"]


def test_both_actions_negated(config):
    text = normalize_text(
        "I don't want to buy or sell a franchise"
    )

    result = match_intents(text, "franchise", config)

    assert result == []






def test_longer_phrase_has_priority():
    from app.services.intelligence.intent_matcher import find_keyword_matches

    text = normalize_text("I am looking for a franchise")

    result = find_keyword_matches(
        text,
        ["looking for", "looking"]
    )

    assert result == ["looking for"]


def test_duplicate_keyword_matches_are_removed():
    from app.services.intelligence.intent_matcher import find_keyword_matches

    text = normalize_text("I want to buy a franchise")

    result = find_keyword_matches(
        text,
        ["buy", "buy"]
    )

    assert result == ["buy"]


def test_partial_word_does_not_match_intent(config):
    text = normalize_text("I want to buyable a franchise")

    result = match_intents(text, "franchise", config)

    assert "BUY" not in result


def test_conflicting_intents_are_preserved(config):
    text = normalize_text("I want to buy or sell a franchise")

    result = match_intents(text, "franchise", config)

    assert set(result) == {"BUY", "SELL"}
