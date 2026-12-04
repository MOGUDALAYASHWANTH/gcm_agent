def handle_faq(payload: dict) -> dict:
    faq_result = payload.get("faq_result")
    if not isinstance(faq_result, dict):
        raise ValueError("FAQ result is required")
    if faq_result.get("status") != "faq_matched":
        raise ValueError("A successfully matched FAQ is required")

    return {
        "status": "matched",
        "entity": "company_information",
        "intent": "FAQ",
        "action": "answer_faq",
        "message": faq_result["message"],
        "faq_id": faq_result.get("faq_id"),
        "faq_category": faq_result.get("faq_category"),
        "source_document": faq_result.get("source_document"),
        "confidence": faq_result.get("confidence"),
        "matched_keywords": faq_result.get("matched_keywords", []),
    }
