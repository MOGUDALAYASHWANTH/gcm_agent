
from unittest.mock import MagicMock
from uuid import uuid4

from app.services.conversation import conversation_service


CLIENT_ID = uuid4()
CONVERSATION_ID = str(uuid4())


def setup_conversation(monkeypatch):
    """Disable existing persistent state for isolated unit tests."""
    monkeypatch.setattr(
        conversation_service,
        "get_persistent_state",
        lambda **kwargs: None,
    )


def test_rag_handles_unknown_entity(monkeypatch):
    setup_conversation(monkeypatch)

    original_result = {
        "status": "entity_not_found",
        "entity": None,
        "intent": None,
        "action": None,
        "message": "I couldn't identify what you are looking for.",
    }

    monkeypatch.setattr(
        conversation_service,
        "match_faq",
        lambda **kwargs: {"status": "faq_not_found"},
    )

    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: original_result,
    )

    def fake_dispatch(action, payload, registry):
        assert action == "answer_from_knowledge"
        assert payload["client_id"] == CLIENT_ID
        assert payload["query"] == "Tell me about your company"

        return {
            "status": "knowledge_found",
            "action": "answer_from_knowledge",
            "message": "We provide franchise consulting.",
            "sources": [{"document_name": "services.txt"}],
        }

    monkeypatch.setattr(
        conversation_service,
        "dispatch_action",
        fake_dispatch,
    )

    result = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=CONVERSATION_ID,
        user_message="Tell me about your company",
        config={
            "capabilities": {
                "faq": False,
                "listing_search": True,
                "document_knowledge": True,
            }
        },
        db=MagicMock(),
        client_id=CLIENT_ID,
    )

    assert result["status"] == "knowledge_found"
    assert result["action"] == "answer_from_knowledge"
    assert len(result["sources"]) == 1


# def test_rag_no_results_preserves_original_response(monkeypatch):
#     setup_conversation(monkeypatch)

#     original_result = {
#         "status": "entity_not_found",
#         "entity": None,
#         "intent": None,
#         "action": None,
#         "message": "I couldn't identify what you are looking for.",
#     }

#     monkeypatch.setattr(
#         conversation_service,
#         "match_faq",
#         lambda **kwargs: {"status": "faq_not_found"},
#     )

#     monkeypatch.setattr(
#         conversation_service,
#         "process_user_input",
#         lambda *args, **kwargs: original_result,
#     )

#     monkeypatch.setattr(
#         conversation_service,
#         "dispatch_action",
#         lambda **kwargs: {
#             "status": "knowledge_not_found",
#             "message": "No relevant documents found.",
#             "sources": [],
#         },
#     )

#     result = conversation_service.process_conversation_message(
#         client_name="bizworldusa",
#         conversation_id=CONVERSATION_ID,
#         user_message="Some unrelated question",
#         config={
#             "capabilities": {
#                 "faq": False,
#                 "document_knowledge": True,
#             }
#         },
#         db=MagicMock(),
#         client_id=CLIENT_ID,
#     )

#     assert result == original_result




def test_rag_no_results_returns_unsupported_action_response(monkeypatch):
    setup_conversation(monkeypatch)

    original_result = {
        "status": "entity_not_found",
        "entity": None,
        "intent": None,
        "action": None,
        "message": "I couldn't identify what you are looking for.",
    }

    monkeypatch.setattr(
        conversation_service,
        "match_faq",
        lambda **kwargs: {"status": "faq_not_found"},
    )

    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: original_result,
    )

    monkeypatch.setattr(
        conversation_service,
        "dispatch_action",
        lambda **kwargs: {
            "status": "knowledge_not_found",
            "message": "No relevant documents found.",
            "sources": [],
        },
    )

    result = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=CONVERSATION_ID,
        user_message="Some unrelated question",
        config={
            "capabilities": {
                "faq": False,
                "document_knowledge": True,
            }
        },
        db=MagicMock(),
        client_id=CLIENT_ID,
    )

    assert result["status"] == "action_not_supported"
    assert result["action"] == "suggest_supported_actions"
    assert "isn't integrated yet" in result["message"]
    assert result["sources"] == []


def test_action_matching_runs_before_faq_fallback(monkeypatch):
    setup_conversation(monkeypatch)

    monkeypatch.setattr(
        conversation_service,
        "match_faq",
        lambda **kwargs: {
            "status": "faq_matched",
            "action": "answer_faq",
            "message": "Our company provides business services.",
        },
    )

    # The request classifier runs first; this FAQ-only request has no action match.
    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: {"status": "entity_not_found", "entity": None},
    )

    def fake_dispatch(action, payload, registry):
        assert action == "answer_faq"

        return {
            "status": "matched",
            "action": "answer_faq",
            "message": "Our company provides business services.",
        }

    monkeypatch.setattr(
        conversation_service,
        "dispatch_action",
        fake_dispatch,
    )

    result = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=CONVERSATION_ID,
        user_message="What services do you provide?",
        config={
            "capabilities": {
                "faq": True,
                "document_knowledge": True,
            },
            "knowledge_base": {
                "faqs": [{"question": "What services do you provide?"}]
            },
        },
        db=MagicMock(),
        client_id=CLIENT_ID,
    )

    assert result["action"] == "answer_faq"


def test_listing_search_takes_priority_over_rag(monkeypatch):
    setup_conversation(monkeypatch)

    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: {
            "status": "matched",
            "entity": "gas_station",
            "intent": "BUY",
            "action": "gas_station_buy",
            "message": None,
        },
    )

    monkeypatch.setattr(
        conversation_service,
        "dispatch_action",
        lambda action, payload, registry: {
            "status": "matched",
            "action": action,
            "message": "Please specify your location.",
            "needs_location": True,
        },
    )

    save_mock = MagicMock()

    monkeypatch.setattr(
        conversation_service,
        "save_persistent_state",
        save_mock,
    )

    result = conversation_service.process_conversation_message(
        client_name="bizworldusa",
        conversation_id=CONVERSATION_ID,
        user_message="I want to buy a gas station",
        config={
            "capabilities": {
                "faq": False,
                "listing_search": True,
                "document_knowledge": True,
            }
        },
        db=MagicMock(),
        client_id=CLIENT_ID,
    )

    assert result["action"] == "gas_station_buy"
    assert result["needs_location"] is True
    save_mock.assert_called_once()
