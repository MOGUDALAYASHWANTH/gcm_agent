import json
from pathlib import Path
from uuid import uuid4
from unittest.mock import MagicMock

import pytest

from app.services.knowledge.faq_matcher import match_faq
from app.services.conversation import conversation_service
from app.services.conversation.conversation_state import ConversationState


CONFIG_PATH = (
    Path(__file__).resolve().parents[2]
    / "app" / "services" / "intelligence" / "configs" / "bizworldusa.json"
)
CATALOG_PATH = CONFIG_PATH.with_name("bizworldusa_faqs.json")


@pytest.fixture(scope="module")
def config():
    main = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    main["knowledge_base"]["faqs"] = catalog["faqs"]
    main["knowledge_base"]["minimum_score"] = catalog["matching"]["minimum_score"]
    main["knowledge_base"]["ambiguity_margin"] = catalog["matching"]["ambiguity_margin"]
    return main


def test_natural_language_services_question_matches(config):
    result = match_faq("How can BizWorldUSA help me?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_id"] == "faq_001"


def test_company_overview_uses_general_user_answer(config):
    result = match_faq("What is BizWorldUSA.com?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "general_user"


def test_banner_fee_question_matches_category_and_synonyms(config):
    result = match_faq("How much does it cost to post a banner advertisement?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "banner_advertising"


def test_multiple_ad_question_uses_natural_variant(config):
    result = match_faq("Can I post multiple ads?", config)
    assert result["status"] == "faq_matched"
    assert "as many as you wish" in result["message"].lower()


def test_business_request_renewal_uses_buyer_answer(config):
    result = match_faq("Can I renew my business request?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "buyer_services"
    assert "no need for renewal" in result["message"].lower()


def test_generic_ad_renewal_asks_for_context(config):
    result = match_faq("How do I renew my advertisement?", config)
    assert result["status"] == "faq_ambiguous"


def test_disabled_legacy_password_faq_is_not_returned(config):
    result = match_faq("What happens if I forget my password?", config)
    assert result["status"] == "faq_not_found"


def test_unrelated_question_does_not_match(config):
    result = match_faq("What is the weather forecast tomorrow?", config)
    assert result["status"] == "faq_not_found"


def test_package_policy_faqs_are_disabled_until_review(config):
    result = match_faq("How much is the monthly package for 50 ads?", config)
    assert result["status"] == "faq_not_found"


def test_explicit_listing_search_is_not_misrouted_to_faq(config, monkeypatch):
    client_id = uuid4()
    monkeypatch.setattr(conversation_service, "get_persistent_state", lambda **kwargs: None)
    monkeypatch.setattr(
        conversation_service,
        "_run_faq",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("FAQ should be skipped")),
    )
    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: {
            "status": "matched", "entity": "gas_station", "intent": "BUY",
            "action": "gas_station_buy", "parameters": {},
        },
    )
    monkeypatch.setattr(
        conversation_service,
        "_dispatch_matched_action",
        lambda *args, **kwargs: {"status": "matched", "action": "gas_station_buy"},
    )
    result = conversation_service.process_conversation_message(
        client_name="bizworldusa", conversation_id=str(uuid4()),
        user_message="I want to buy a gas station in Dallas", config=config,
        db=MagicMock(), client_id=client_id,
    )
    assert result["action"] == "gas_station_buy"


def test_faq_is_checked_before_general_action_matching(config, monkeypatch):
    client_id = uuid4()
    monkeypatch.setattr(conversation_service, "get_persistent_state", lambda **kwargs: None)
    monkeypatch.setattr(
        conversation_service,
        "_run_faq",
        lambda *args, **kwargs: {
            "status": "matched", "action": "answer_faq", "message": "FAQ answer"
        },
    )
    monkeypatch.setattr(
        conversation_service,
        "process_user_input",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("Action matcher should not run")),
    )
    result = conversation_service.process_conversation_message(
        client_name="bizworldusa", conversation_id=str(uuid4()),
        user_message="How can BizWorldUSA help me?", config=config,
        db=MagicMock(), client_id=client_id,
    )
    assert result["action"] == "answer_faq"


def test_listing_detail_context_keeps_priority_over_faq(config, monkeypatch):
    client_id = uuid4()
    state = ConversationState(
        client_name="bizworldusa", conversation_id=str(uuid4()),
        last_search_context={"listing_ids": ["L1", "L2"], "selected_listing_id": None},
    )
    monkeypatch.setattr(conversation_service, "get_persistent_state", lambda **kwargs: state)
    monkeypatch.setattr(conversation_service, "is_listing_detail_request", lambda *args, **kwargs: True)
    monkeypatch.setattr(
        conversation_service,
        "dispatch_action",
        lambda **kwargs: {"status": "matched", "action": "describe_listing", "message": "Listing details"},
    )
    monkeypatch.setattr(
        conversation_service,
        "_run_faq",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("FAQ should not run")),
    )
    result = conversation_service.process_conversation_message(
        client_name="bizworldusa", conversation_id=state.conversation_id,
        user_message="What is its price?", config=config,
        db=MagicMock(), client_id=client_id,
    )
    assert result["action"] == "describe_listing"


def test_financial_acronym_faqs_accept_paraphrases(config):
    ebitda = match_faq("What is EBITDA?", config)
    sde = match_faq("What does SDE mean?", config)
    assert ebitda["status"] == "faq_matched"
    assert "earnings before interest" in ebitda["message"].lower()
    assert sde["status"] == "faq_matched"


def test_escrow_and_nda_questions_accept_short_natural_forms(config):
    escrow = match_faq("What is escrow?", config)
    nda = match_faq("Do I need to sign an NDA?", config)
    assert escrow["status"] == "faq_matched"
    assert nda["status"] == "faq_matched"


def test_banner_advertisement_acronym_matches(config):
    result = match_faq("What is BBA?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "banner_advertising"


def test_seller_confidentiality_question_accepts_paraphrase(config):
    result = match_faq("How can I keep my business sale confidential?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "seller_services"


def test_down_payment_question_accepts_paraphrase(config):
    result = match_faq("How much down payment do I need?", config)
    assert result["status"] == "faq_matched"
    assert "20 to 40%" in result["message"].lower()


def test_due_diligence_definition_matches_natural_question(config):
    result = match_faq("What is due diligence?", config)
    assert result["status"] == "faq_matched"
    assert "personal review and verification" in result["message"].lower()


def test_down_payment_question_selects_amount_answer(config):
    result = match_faq("How much down payment do I need?", config)
    assert result["status"] == "faq_matched"
    assert "20 to 40%" in result["message"].lower()


def test_contact_seller_question_matches_buyer_faq(config):
    result = match_faq("How do I contact the seller?", config)
    assert result["status"] == "faq_matched"
    assert result["faq_category"] == "buyer_services"
