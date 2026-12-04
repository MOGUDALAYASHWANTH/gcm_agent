import re

from app.services.intelligence.text_normalizer import normalize_text
from app.services.intelligence.entity_matcher import match_entities
from app.services.intelligence.intent_matcher import (
    get_intent_match_details,
)
from app.services.intelligence.request_extractor import (
    extract_additional_terms,
    extract_request_parameters,
)


def _has_explicit_multi_action_choice(text: str, candidates: list[dict]) -> bool:
    """Do not auto-select when the visitor explicitly asks between actions."""
    if len(candidates) < 2:
        return False
    top_score = candidates[0]["score"]
    second_score = candidates[1]["score"]
    if top_score == second_score:
        return True

    # Only treat a conjunction as a choice when it sits BETWEEN the matched
    # action phrases. An unrelated filter such as "and under $500k" must not
    # turn a clear "for sale" request into an intent conflict.
    first_two = candidates[:2]
    spans = []
    for item in first_two:
        match = re.search(r"(?<!\w)" + re.escape(item["best_keyword"]) + r"(?!\w)", text)
        if match:
            spans.append((match.start(), match.end()))
    if len(spans) != 2:
        return False
    spans.sort()
    between = text[spans[0][1]:spans[1][0]]
    return bool(re.search(r"\b(?:or|and)\b", between))


def process_user_input(text: str, config: dict) -> dict:
    """Extract intent, entity and parameters from a natural-language request."""
    normalized_text = normalize_text(text)
    entities = match_entities(normalized_text, config)

    if not entities:
        return {
            "status": "entity_not_found", "entity": None, "intent": None,
            "action": None, "message": "I couldn't identify what you are looking for.",
            "matched_keywords": [], "parameters": {},
        }

    if len(entities) > 1:
        return {
            "status": "multiple_entities", "entities": entities,
            "intent": None, "action": None,
            "message": "Could you clarify which subject you want help with?",
            "matched_keywords": [], "parameters": extract_request_parameters(text),
        }

    entity = entities[0]
    candidates = get_intent_match_details(normalized_text, entity, config)

    if not candidates:
        return {
            "status": "intent_not_found", "entity": entity, "intent": None,
            "action": None,
            "message": f"What would you like to do regarding {entity.replace('_', ' ')}?",
            "matched_keywords": {"entity": [entity]},
            "parameters": extract_request_parameters(text),
        }

    if len(candidates) > 1 and _has_explicit_multi_action_choice(normalized_text, candidates):
        return {
            "status": "clarification_required", "entity": entity,
            "matched_intents": [item["intent"] for item in candidates],
            "intent": None, "action": None,
            "message": "Could you clarify which action you want to take?",
            "matched_keywords": {
                item["intent"]: item["matched_keywords"] for item in candidates
            },
            "parameters": extract_request_parameters(text),
        }

    selected = candidates[0]
    entity_config = config["entities"][entity]
    intent_config = entity_config["intents"][selected["intent"]]
    parameters = extract_request_parameters(text)
    all_matched_keywords = [entity] + selected["matched_keywords"]

    return {
        "status": "matched",
        "entity": entity,
        "intent": selected["intent"],
        "action": intent_config.get("action"),
        "message": None,
        "matched_keywords": {
            "entity": [entity],
            "intent": selected["matched_keywords"],
        },
        "parameters": parameters,
        "additional_terms": extract_additional_terms(
            normalized_text, all_matched_keywords
        ),
        "candidate_intents": [item["intent"] for item in candidates],
    }
