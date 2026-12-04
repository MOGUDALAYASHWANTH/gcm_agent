
import copy
import pytest

from app.services.intelligence.config_loader import load_client_config
from app.services.intelligence.config_validator import validate_client_config


@pytest.fixture
def config():
    return load_client_config("bizworldusa")


def test_valid_configuration(config):
    assert validate_client_config(config, "bizworldusa") is True


def test_missing_client_name(config):
    invalid = copy.deepcopy(config)
    invalid.pop("client")

    with pytest.raises(ValueError, match="Client name"):
        validate_client_config(invalid)


def test_client_name_mismatch(config):
    with pytest.raises(ValueError, match="Client name mismatch"):
        validate_client_config(config, "rlsalliance")


def test_missing_entities(config):
    invalid = copy.deepcopy(config)
    invalid["entities"] = {}

    with pytest.raises(ValueError, match="Entities"):
        validate_client_config(invalid)


def test_entity_without_keywords(config):
    invalid = copy.deepcopy(config)
    invalid["entities"]["franchise"]["keywords"] = []

    with pytest.raises(ValueError, match="must have keywords"):
        validate_client_config(invalid)


def test_duplicate_entity_keywords(config):
    invalid = copy.deepcopy(config)
    invalid["entities"]["franchise"]["keywords"].append("franchise")

    with pytest.raises(ValueError, match="duplicate keywords"):
        validate_client_config(invalid)


def test_intent_without_keywords(config):
    invalid = copy.deepcopy(config)
    invalid["entities"]["franchise"]["intents"]["BUY"]["keywords"] = []

    with pytest.raises(ValueError, match="must have keywords"):
        validate_client_config(invalid)


def test_intent_without_action(config):
    invalid = copy.deepcopy(config)
    invalid["entities"]["franchise"]["intents"]["BUY"].pop("action")

    with pytest.raises(ValueError, match="must have an action"):
        validate_client_config(invalid)


def test_entity_with_empty_intents_is_valid(config):
    invalid = copy.deepcopy(config)

    invalid["entities"]["franchise"]["intents"] = {}

    assert validate_client_config(invalid) is True
