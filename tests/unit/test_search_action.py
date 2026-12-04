from unittest.mock import patch

from app.services.actions.search_action import handle_search


@patch("app.services.actions.search_action.search_listings")
def test_search_without_location(mock_search):
    mock_search.return_value = {
        "source": "MOCK_BIZWORLDUSA",
        "total_count": 4,
        "results": [{"listing_id": "MOCK-001"}],
    }

    result = handle_search({
        "entity": "gas_station",
        "intent": "BUY",
    })

    assert result["total_count"] == 4
    assert result["needs_location"] is True
    assert any(term in result["message"] for term in ("narrow", "location", "city", "state", "area"))


@patch("app.services.actions.search_action.search_listings")
def test_search_with_location(mock_search):
    mock_search.return_value = {
        "source": "MOCK_BIZWORLDUSA",
        "total_count": 2,
        "results": [
            {"listing_id": "MOCK-001"},
            {"listing_id": "MOCK-002"},
        ],
    }

    result = handle_search({
        "entity": "gas_station",
        "intent": "BUY",
        "location": "California",
    })

    assert result["total_count"] == 2
    assert result["needs_location"] is False
    assert "California" in result["message"]


@patch("app.services.actions.search_action.search_listings")
def test_search_with_no_location_results(mock_search):
    mock_search.return_value = {
        "source": "MOCK_BIZWORLDUSA",
        "total_count": 0,
        "results": [],
    }

    result = handle_search({
        "entity": "gas_station",
        "intent": "BUY",
        "location": "Alaska",
    })

    assert result["total_count"] == 0
    assert result["needs_location"] is True
    assert any(term in result["message"] for term in ("another location", "nearby city", "different area", "try another", "somewhere else"))


def test_search_requires_entity_and_intent():
    try:
        handle_search({"entity": "gas_station"})
        assert False, "Expected ValueError"
    except ValueError:
        pass