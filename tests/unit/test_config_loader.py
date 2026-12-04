
import pytest

from app.services.intelligence.config_loader import (
    load_client_config
)

import pytest

from app.services.intelligence.config_loader import load_client_config




def test_load_bizworldusa_config():

    config = load_client_config("bizworldusa")

    assert config["client"] == "bizworldusa"
    assert "entities" in config
    assert "franchise" in config["entities"]

    print("\nConfiguration loaded successfully!")
    print("Client:", config["client"])
    print(
        "Entities:",
        list(config["entities"].keys())
    )


def test_unknown_client_config():

    with pytest.raises(FileNotFoundError):
        load_client_config("unknown_client")




def test_client_name_is_case_insensitive():
    config = load_client_config("BIZWORLDUSA")

    assert config["client"] == "bizworldusa"


def test_empty_client_name():
    with pytest.raises(ValueError, match="Invalid client name"):
        load_client_config("")


def test_path_traversal_is_rejected():
    with pytest.raises(ValueError, match="Invalid client name format"):
        load_client_config("../bizworldusa")


def test_invalid_client_name_characters():
    with pytest.raises(ValueError, match="Invalid client name format"):
        load_client_config("bizworldusa@123")


def test_non_string_client_name():
    with pytest.raises(ValueError, match="Invalid client name"):
        load_client_config(None)
