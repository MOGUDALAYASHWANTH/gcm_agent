import pytest

from app.services.actions.action_router import dispatch_action
from app.services.actions.action_registry import ACTION_HANDLERS


def test_dispatch_faq_action():
    faq_result = {
        "status": "faq_matched",
        "faq_id": "faq_001",
        "action": "answer_faq",
        "message": "We provide business services."
    }

    result = dispatch_action(
        action="answer_faq",
        payload={"faq_result": faq_result},
        registry=ACTION_HANDLERS,
    )

    assert result["status"] == "matched"
    assert result["intent"] == "FAQ"
    assert result["message"] == "We provide business services."


def test_unknown_action_returns_unsupported():
    result = dispatch_action(
        action="unknown_action",
        payload={},
        registry=ACTION_HANDLERS,
    )

    assert result["status"] == "action_not_supported"


def test_empty_action_is_rejected():
    with pytest.raises(ValueError):
        dispatch_action(
            action="",
            payload={},
            registry=ACTION_HANDLERS,
        )


def test_invalid_payload_is_rejected():
    with pytest.raises(ValueError):
        dispatch_action(
            action="answer_faq",
            payload=[],
            registry=ACTION_HANDLERS,
        )