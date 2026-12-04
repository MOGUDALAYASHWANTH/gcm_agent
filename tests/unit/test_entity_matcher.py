
from app.services.intelligence.config_loader import (
    load_client_config
)

from app.services.intelligence.text_normalizer import (
    normalize_text
)

from app.services.intelligence.entity_matcher import (
    match_entities
)


config = load_client_config("bizworldusa")


def test_franchise_entity():

    text = normalize_text(
        "I want to buy a franchise"
    )

    result = match_entities(text, config)

    assert result == ["franchise"]


def test_commercial_property_entity():

    text = normalize_text(
        "Show me commercial properties"
    )

    result = match_entities(text, config)

    assert result == ["commercial_property"]


def test_financing_entity():

    text = normalize_text(
        "I need a business loan"
    )

    result = match_entities(text, config)

    assert result == ["financing"]


def test_multiple_entities():

    text = normalize_text(
        "I want a franchise and commercial property"
    )

    result = match_entities(text, config)

    assert result == [
        "franchise",
        "commercial_property"
    ]


def test_unknown_entity():

    text = normalize_text(
        "Tell me about restaurants"
    )

    result = match_entities(text, config)

    assert result == []


def test_partial_word_should_not_match():

    text = normalize_text(
        "I like franchisement"
    )

    result = match_entities(text, config)

    assert result == []
