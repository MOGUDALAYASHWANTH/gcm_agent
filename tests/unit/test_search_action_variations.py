from unittest.mock import patch

from app.services.actions.search_action import handle_search


def _search_result(count=4):
    return {
        "source": "MOCK_BIZWORLDUSA",
        "total_count": count,
        "results": [{"listing_id": f"MOCK-{i:03d}"} for i in range(1, count + 1)],
    }


def test_nationwide_search_uses_different_natural_wording_and_keeps_facts():
    with patch("app.services.actions.search_action.search_listings", return_value=_search_result(4)):
        with patch("app.services.actions.search_action.random.choice", side_effect=lambda choices: choices[0]):
            first = handle_search({"entity": "gas_station", "intent": "BUY"})
        with patch("app.services.actions.search_action.random.choice", side_effect=lambda choices: choices[-1]):
            second = handle_search({"entity": "gas_station", "intent": "BUY"})

    assert first["message"] != second["message"]
    for result in (first, second):
        assert "4" in result["message"]
        assert "gas station" in result["message"]
        assert result["needs_location"] is True
        assert result["total_count"] == 4
        assert len(result["results"]) == 4
        assert result["source"] == "MOCK_BIZWORLDUSA"
        assert result["action"] == "search_listings"


def test_location_search_variants_preserve_location_and_count():
    with patch("app.services.actions.search_action.search_listings", return_value=_search_result(2)):
        with patch("app.services.actions.search_action.random.choice", side_effect=lambda choices: choices[-1]):
            result = handle_search({
                "entity": "franchise",
                "intent": "LOOK",
                "location": "Dallas",
            })

    assert "2" in result["message"]
    assert "franchise" in result["message"]
    assert "Dallas" in result["message"]
    assert result["needs_location"] is False
    assert result["location"] == "Dallas"
    assert result["total_count"] == 2


def test_singular_result_uses_singular_grammar():
    with patch("app.services.actions.search_action.search_listings", return_value=_search_result(1)):
        with patch("app.services.actions.search_action.random.choice", side_effect=lambda choices: choices[1]):
            result = handle_search({"entity": "gas_station", "intent": "BUY"})

    assert "1" in result["message"]
    assert "listing" in result["message"]
    assert "listings" not in result["message"]
    assert "There is 1" in result["message"]


def test_no_results_still_asks_for_another_location():
    with patch("app.services.actions.search_action.search_listings", return_value=_search_result(0)):
        with patch("app.services.actions.search_action.random.choice", side_effect=lambda choices: choices[0]):
            result = handle_search({
                "entity": "gas_station",
                "intent": "BUY",
                "location": "Alaska",
            })

    assert "Alaska" in result["message"]
    assert result["needs_location"] is True
    assert result["total_count"] == 0
    assert result["results"] == []
