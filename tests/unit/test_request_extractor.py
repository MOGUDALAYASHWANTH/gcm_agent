from app.services.intelligence.request_extractor import (
    extract_location,
    extract_request_parameters,
)


def test_extract_city_location():
    assert extract_location("Buy a gas station in Dallas") == "Dallas"


def test_extract_city_and_state():
    assert extract_location("Find a franchise near Dallas, Texas") == "Dallas, Texas"


def test_extract_location_without_following_filters():
    params = extract_request_parameters("Show me a franchise in Dallas for under $500k")
    assert params["location"] == "Dallas"
    assert params["price_max_text"] == "$500k"


def test_do_not_treat_near_me_as_location():
    assert extract_location("Find a gas station near me") is None


def test_extract_numeric_price_bounds():
    params = extract_request_parameters("Find a franchise in Dallas under $500k")
    assert params["price_max"] == 500000

    params = extract_request_parameters("Find a gas station in Houston over $1.2m")
    assert params["price_min"] == 1200000
