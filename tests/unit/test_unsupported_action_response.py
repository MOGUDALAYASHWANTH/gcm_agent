
from app.services.conversation.unsupported_action_response import (
    build_unsupported_action_response,
)


def test_fallback_lists_only_registered_client_actions():
    config = {
        "client": "bizworldusa",
        "capabilities": {
            "faq": True,
            "listing_search": True,
        },
        "entities": {
            "franchise": {
                "intents": {
                    "LOOK": {"action": "franchise_look"},
                    "BUY": {"action": "franchise_buy"},
                    "SELL": {"action": "franchise_sell"},
                }
            },
            "gas_station": {
                "intents": {
                    "LOOK": {"action": "gas_station_look"},
                    "BUY": {"action": "gas_station_buy"},
                }
            },
        },
    }

    result = build_unsupported_action_response(config)

    assert result["status"] == "action_not_supported"
    assert result["action"] == "suggest_supported_actions"

    message = result["message"]

    assert "Find franchises" in message
    assert "Buy franchises" in message
    assert "Find gas stations" in message
    assert "Buy gas stations" in message
    assert "Ask about our services" in message

    # Configured but not registered: must not be advertised.
    assert "Sell franchises" not in message


def test_fallback_without_enabled_capabilities():
    config = {
        "capabilities": {
            "faq": False,
            "listing_search": False,
        },
        "entities": {},
    }

    result = build_unsupported_action_response(config)

    assert result["status"] == "action_not_supported"
    assert "isn't integrated yet" in result["message"]
    assert result["sources"] == []
