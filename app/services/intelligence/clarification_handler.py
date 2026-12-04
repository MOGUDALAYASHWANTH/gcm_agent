
from app.services.intelligence.text_normalizer import normalize_text
from app.services.intelligence.intent_matcher import match_intents


def resolve_intent_clarification(
    user_reply: str,
    entity_name: str,
    config: dict
) -> dict:

    normalized_text = normalize_text(user_reply)

    entity_config = config.get("entities", {}).get(entity_name)

    if not entity_config:
        return {
            "status": "entity_not_found",
            "message": "I couldn't identify the original subject."
        }

    matched_intents = match_intents(
        normalized_text,
        entity_name,
        config
    )

    if not matched_intents:
        return {
            "status": "clarification_required",
            "entity": entity_name,
            "message": "I couldn't understand your choice. Could you clarify?"
        }

    if len(matched_intents) > 1:
        return {
            "status": "clarification_required",
            "entity": entity_name,
            "matched_intents": matched_intents,
            "message": "Please choose only one action."
        }

    intent = matched_intents[0]
    action = entity_config["intents"][intent].get("action")

    return {
        "status": "matched",
        "entity": entity_name,
        "intent": intent,
        "action": action,
        "message": None
    }
