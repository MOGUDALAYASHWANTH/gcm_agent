from app.services.knowledge.faq_matcher import match_faq


CONFIG = {
    "knowledge_base": {
        "faqs": [
            {
                "id": "faq_001",
                "keywords": [
                    "what services do you offer",
                    "services provided"
                ],
                "answer": "We provide business-related services."
            },
            {
                "id": "faq_002",
                "keywords": [
                    "what categories do you support"
                ],
                "answer": "We support several business categories."
            }
        ]
    }
}


def test_faq_matches_services_question():
    result = match_faq(
        "What services do you offer?",
        CONFIG
    )

    assert result["status"] == "faq_matched"
    assert result["faq_id"] == "faq_001"
    assert result["message"] == "We provide business-related services."


def test_faq_matches_category_question():
    result = match_faq(
        "What categories do you support?",
        CONFIG
    )

    assert result["status"] == "faq_matched"
    assert result["faq_id"] == "faq_002"


def test_faq_returns_not_found_for_unrelated_question():
    result = match_faq(
        "Tell me about the weather",
        CONFIG
    )

    assert result["status"] == "faq_not_found"