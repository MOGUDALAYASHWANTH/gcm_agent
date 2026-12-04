
import pytest

from app.services.intelligence.text_normalizer import (
    normalize_text
)


def test_lowercase_conversion():
    assert normalize_text(
        "BUY A FRANCHISE"
    ) == "buy a franchise"


def test_punctuation_removal():
    assert normalize_text(
        "I want a franchise!"
    ) == "i want a franchise"


def test_multiple_spaces():
    assert normalize_text(
        "I   am    buying   a franchise"
    ) == "i am buying a franchise"


def test_special_characters():
    assert normalize_text(
        "Buy/Sell Franchise"
    ) == "buy sell franchise"


def test_leading_and_trailing_spaces():
    assert normalize_text(
        "  looking for a franchise  "
    ) == "looking for a franchise"


def test_empty_string():
    assert normalize_text("") == ""


def test_invalid_input():
    with pytest.raises(TypeError):
        normalize_text(123)
