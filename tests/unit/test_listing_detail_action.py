from app.services.actions.listing_detail_action import (
    handle_describe_listing,
    is_listing_detail_request,
)


def _context():
    return {
        "entity": "gas_station",
        "intent": "BUY",
        "location": "California",
        "source": "MOCK_BIZWORLDUSA",
        "listing_ids": ["MOCK-001", "MOCK-002"],
        "selected_listing_id": None,
    }


def test_detects_natural_second_listing_followup():
    assert is_listing_detail_request("Tell me about the second one", True)


def test_does_not_detect_detail_followup_without_search_context():
    assert not is_listing_detail_request("Tell me about the second one", False)


def test_describes_second_listing():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "Tell me about the second one",
    })
    assert result["status"] == "listing_details_found"
    assert result["results"][0]["listing_id"] == "MOCK-002"
    assert "San Diego" in result["message"]
    assert "$980,000" in result["message"]


def test_answers_price_for_selected_listing_reference():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "What is the asking price of the first listing?",
    })
    assert result["results"][0]["listing_id"] == "MOCK-001"
    assert "$1,250,000" in result["message"]


def test_resolves_listing_by_city_name():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "Tell me about the San Diego gas station",
    })
    assert result["results"][0]["listing_id"] == "MOCK-002"


def test_explains_when_requested_financial_detail_is_missing():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "What is the annual revenue of the second one?",
    })
    assert result["status"] == "listing_details_found"
    assert "does not include annual revenue" in result["message"]


def test_asks_which_listing_when_multiple_and_no_reference():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "Tell me more about these listings",
    })
    assert result["status"] == "clarification_required"
    assert "Which one" in result["message"]


def test_reports_missing_search_context():
    result = handle_describe_listing({
        "last_search_context": {},
        "original_query": "Tell me about the first one",
    })
    assert result["status"] == "listing_context_missing"


def test_conversation_pipeline_remembers_selected_listing(monkeypatch):
    import json
    import uuid
    from pathlib import Path

    from app.services.conversation import conversation_service

    project_root = Path(__file__).resolve().parents[2]
    config = json.loads(
        (project_root / "app/services/intelligence/configs/bizworldusa.json").read_text(
            encoding="utf-8"
        )
    )
    saved = {}

    def fake_get_state(**kwargs):
        return saved.get(kwargs["conversation_id"])

    def fake_save_state(**kwargs):
        saved[kwargs["state"].conversation_id] = kwargs["state"]

    def fake_clear_state(**kwargs):
        saved.pop(kwargs["conversation_id"], None)

    monkeypatch.setattr(conversation_service, "get_persistent_state", fake_get_state)
    monkeypatch.setattr(conversation_service, "save_persistent_state", fake_save_state)
    monkeypatch.setattr(conversation_service, "clear_persistent_state", fake_clear_state)

    conversation_id = str(uuid.uuid4())
    client_id = uuid.uuid4()

    search = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=conversation_id,
        user_message="I want to buy a gas station in California",
        config=config,
        db=None,
        client_id=client_id,
    )
    details = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=conversation_id,
        user_message="Tell me about the second one",
        config=config,
        db=None,
        client_id=client_id,
    )
    follow_up = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=conversation_id,
        user_message="What is its price?",
        config=config,
        db=None,
        client_id=client_id,
    )

    assert len(search["results"]) == 2
    assert details["results"][0]["listing_id"] == "MOCK-002"
    assert follow_up["results"][0]["listing_id"] == "MOCK-002"
    assert "$980,000" in follow_up["message"]


def test_resolves_short_ordinal_reply():
    result = handle_describe_listing({
        "last_search_context": _context(),
        "original_query": "second",
    })
    assert result["status"] == "listing_details_found"
    assert result["results"][0]["listing_id"] == "MOCK-002"
