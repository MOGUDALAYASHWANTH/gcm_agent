import re
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.intelligence.matching_engine import process_user_input
from app.services.intelligence.entity_matcher import match_entities
from app.services.intelligence.request_extractor import (
    extract_clarification_value,
    extract_request_parameters,
)
from app.services.intelligence.clarification_handler import resolve_intent_clarification
from app.services.conversation.conversation_state import ConversationState
from app.services.conversation.conversation_context_service import (
    get_persistent_state,
    save_persistent_state,
    clear_persistent_state,
)
from app.services.knowledge.faq_matcher import match_faq
from app.services.actions.action_router import dispatch_action
from app.services.actions.action_registry import ACTION_HANDLERS
from app.services.actions.listing_detail_action import is_listing_detail_request
from app.services.conversation.unsupported_action_response import (
    build_unsupported_action_response,
)


_NEW_REQUEST_PATTERNS = (
    r"^(?:i\s+)?(?:want|would like|need|wish)\s+to\b",
    r"^(?:i\s+)?(?:am|m)\s+(?:looking|searching)\s+for\b",
    r"^(?:i\s+)?(?:am|m)\s+interested\s+in\b",
    r"^(?:can|could|would|will)\s+you\b",
    r"^(?:please\s+)?(?:find|search|show|list|tell|explain|help|compare|recommend)\b",
    r"^(?:what|why|how|when|where|who|which|do|does|did|is|are|can)\b",
    r"^(?:tell\s+me|i\s+have\s+a\s+question|another\s+question)\b",
)

_NON_LOCATION_REPLIES = {
    "i dont know", "i do not know", "not sure", "im not sure",
    "i am not sure", "maybe", "help", "what do you mean", "why",
    "no", "no thanks", "never mind", "nevermind",
}

_UNSUPPORTED_ACTION_TERMS = re.compile(
    r"\b(?:rent|rental|lease|leasing|manage|management|operate|operating|"
    r"partner|partnership|invest|investment|appraise|valuation|book|booking|"
    r"reserve|reservation|hire|employment)\b",
    re.IGNORECASE,
)

_SEARCH_ACTIONS = {
    "search_listings", "franchise_look", "franchise_buy", "franchise_sell",
    "gas_station_look", "gas_station_buy",
}


def _normalize_for_flow(text: str) -> str:
    normalized = re.sub(r"\s+", " ", (text or "").lower()).strip()
    return re.sub(r"[^\w\s?']", "", normalized)


def _is_new_request_utterance(
    user_message: str,
    matched_result: dict | None = None,
) -> bool:
    normalized = _normalize_for_flow(user_message)
    if not normalized:
        return False
    if normalized in _NON_LOCATION_REPLIES:
        return True
    if matched_result and (matched_result.get("entity") or matched_result.get("entities")):
        return True
    if "?" in user_message:
        return True
    return any(re.search(pattern, normalized) for pattern in _NEW_REQUEST_PATTERNS)



_SEARCH_REQUEST_PATTERNS = (
    r"\b(?:find|search|show|list|browse|explore)\b",
    r"\blook(?:ing)?\s+for\b",
    r"\b(?:i\s+want|i\s+need|i\s+am\s+looking|i'm\s+looking|interested\s+in)\s+(?:to\s+)?(?:buy|sell|purchase|acquire|find)\b",
    r"^\s*(?:buy|purchase|sell|find|show|search|list)\b",
    r"\bfor\s+sale\b",
    r"\bavailable\b",
)

_INFORMATIONAL_FAQ_PATTERNS = (
    r"^(?:what|why|who|whom|whose|when|where|which|how|can|could|do|does|did|is|are|was|were|will|would|should|may|might)\b",
    r"^(?:tell\s+me|explain|describe|i\s+have\s+a\s+question|i\s+want\s+to\s+know|i\s+would\s+like\s+to\s+know|i\s+need\s+to\s+know|can\s+you\s+explain|could\s+you\s+explain)\b",
)


def _is_informational_faq_question(user_message: str) -> bool:
    normalized = _normalize_for_flow(user_message)
    if not normalized:
        return False
    if "?" in (user_message or ""):
        return True
    return any(re.search(pattern, normalized) for pattern in _INFORMATIONAL_FAQ_PATTERNS)


def _is_transactional_search_request(user_message: str, config: dict) -> bool:
    """Keep explicit listing searches ahead of FAQ matching."""
    entities = match_entities(user_message, config)
    if not entities:
        return False
    normalized = _normalize_for_flow(user_message)
    return any(re.search(pattern, normalized) for pattern in _SEARCH_REQUEST_PATTERNS)


def _is_action_enabled(action: str | None, capabilities: dict, config: dict) -> bool:
    if not action or action not in ACTION_HANDLERS:
        return False
    if action in _SEARCH_ACTIONS:
        return bool(capabilities.get("listing_search", False))
    if action == "answer_faq":
        return bool(capabilities.get("faq", False))
    if action == "answer_from_knowledge":
        return bool(capabilities.get("document_knowledge", False))
    if action == "describe_listing":
        return bool(capabilities.get("listing_search", False))
    # Future registered actions can be enabled per client without changing
    # the conversation orchestrator.
    return bool(
        config.get("actions", {}).get(action, False)
        or capabilities.get(action, False)
    )


def _run_faq(user_message: str, config: dict, capabilities: dict) -> dict | None:
    faq_enabled = capabilities.get(
        "faq", bool(config.get("knowledge_base", {}).get("faqs", []))
    )
    if not faq_enabled:
        return None

    faq_result = match_faq(user_message=user_message, config=config)
    if faq_result["status"] == "faq_matched":
        return dispatch_action(
            action=faq_result["action"],
            payload={"faq_result": faq_result},
            registry=ACTION_HANDLERS,
        )
    if faq_result["status"] == "faq_ambiguous":
        return {
            "status": "clarification_required",
            "entity": "company_information",
            "intent": "FAQ",
            "action": "clarify_faq",
            "message": faq_result["message"],
        }
    return None


def _save_listing_search_context(
    db: Session,
    client_id: UUID,
    client_name: str,
    conversation_id: str,
    result: dict,
    original_message: str,
    pending_clarification: str | None = None,
    matched_intents: list[str] | None = None,
) -> None:
    """Persist recent result IDs so later messages can refer to listings."""
    listing_ids = [
        str(item["listing_id"])
        for item in (result.get("results") or [])
        if isinstance(item, dict) and item.get("listing_id")
    ]
    context = {
        "entity": result.get("entity"),
        "intent": result.get("intent"),
        "location": result.get("location"),
        "source": result.get("source", "MOCK_BIZWORLDUSA"),
        "listing_ids": listing_ids,
        "selected_listing_id": None,
    }
    state = ConversationState(
        client_name=client_name,
        conversation_id=conversation_id,
        pending_clarification=pending_clarification,
        entity=result.get("entity"),
        matched_intents=matched_intents or (
            [result.get("intent")] if result.get("intent") else []
        ),
        original_message=original_message,
        last_search_context=context,
    )
    save_persistent_state(db=db, client_id=client_id, state=state)


def _dispatch_matched_action(
    result: dict,
    user_message: str,
    capabilities: dict,
    config: dict,
    client_name: str,
    conversation_id: str,
    db: Session,
    client_id: UUID,
) -> dict:
    action = result.get("action")
    if not _is_action_enabled(action, capabilities, config):
        return build_unsupported_action_response(config)

    parameters = dict(result.get("parameters") or {})
    payload = {
        "entity": result.get("entity"),
        "intent": result.get("intent"),
        "action_name": action,
        "location": parameters.get("location"),
        "parameters": parameters,
        "matched_keywords": result.get("matched_keywords", {}),
        "additional_terms": result.get("additional_terms", []),
        "original_query": user_message,
    }

    action_result = dispatch_action(
        action=action,
        payload=payload,
        registry=ACTION_HANDLERS,
    )

    # Preserve the most recent search results for follow-up detail questions.
    if action in _SEARCH_ACTIONS and action_result.get("status") == "matched":
        _save_listing_search_context(
            db=db,
            client_id=client_id,
            client_name=client_name,
            conversation_id=conversation_id,
            result=action_result,
            original_message=user_message,
            pending_clarification=(
                "search_location" if action_result.get("needs_location") else None
            ),
            matched_intents=[result.get("intent")] if result.get("intent") else [],
        )
    else:
        clear_persistent_state(
            db=db, client_id=client_id, conversation_id=conversation_id
        )

    # Preserve extracted terms/parameters in the result for future live-search
    # adapters and for transparent debugging; current mock search uses location.
    action_result.setdefault("parameters", parameters)
    action_result.setdefault("matched_keywords", result.get("matched_keywords", {}))
    return action_result


def process_conversation_message(
    client_name: str,
    conversation_id: str,
    user_message: str,
    config: dict,
    db: Session,
    client_id: UUID,
) -> dict:
    """Fast request pipeline: clarify -> action match/execute -> FAQ -> RAG."""
    capabilities = config.get("capabilities", {})
    state = get_persistent_state(
        db=db,
        client_id=client_id,
        client_name=client_name,
        conversation_id=conversation_id,
    )

    # 1. Resolve listing-detail follow-ups against the most recent search.
    # This runs before ordinary intent matching because phrases such as
    # "tell me about the second one" may not repeat the business category.
    if state and state.last_search_context and is_listing_detail_request(
        user_message, has_search_context=True
    ):
        if not _is_action_enabled("describe_listing", capabilities, config):
            return build_unsupported_action_response(config)

        detail_result = dispatch_action(
            action="describe_listing",
            payload={
                "last_search_context": state.last_search_context,
                "original_query": user_message,
            },
            registry=ACTION_HANDLERS,
        )
        selected_listing_id = detail_result.get("selected_listing_id")
        if selected_listing_id:
            state.last_search_context["selected_listing_id"] = selected_listing_id
            save_persistent_state(db=db, client_id=client_id, state=state)
        return detail_result

    # 1. Pending location: first determine whether this is a new supported
    # action/request. Only treat it as a location if it is not a new request.
    if state and state.pending_clarification == "search_location":
        if not state.matched_intents:
            raise ValueError("Search context is missing its intent")

        candidate = process_user_input(user_message, config)
        if not _is_new_request_utterance(user_message, candidate):
            # Merge the original request with the clarification reply so filters
            # supplied earlier (budget, price bounds, etc.) are not lost. The
            # clarification parser extracts only the requested value, e.g.
            # "Yes, the location is California" -> "California".
            combined_query = f"{state.original_message or ''} {user_message}".strip()
            parameters = extract_request_parameters(combined_query)
            location = extract_clarification_value(user_message, field="location")
            if location:
                parameters["location"] = location

            if not location:
                return {
                    "status": "clarification_required",
                    "entity": state.entity,
                    "intent": state.matched_intents[0],
                    "action": "search_listings",
                    "message": "I can use a city or state for the search. Which location would you prefer?",
                    "needs_location": True,
                }

            action_result = dispatch_action(
                action="search_listings",
                payload={
                    "entity": state.entity,
                    "intent": state.matched_intents[0],
                    "location": location,
                    "parameters": parameters,
                    "original_query": combined_query,
                },
                registry=ACTION_HANDLERS,
            )
            _save_listing_search_context(
                db=db,
                client_id=client_id,
                client_name=client_name,
                conversation_id=conversation_id,
                result=action_result,
                original_message=combined_query,
                pending_clarification=(
                    "search_location" if action_result.get("needs_location") else None
                ),
                matched_intents=[state.matched_intents[0]],
            )
            return action_result

        clear_persistent_state(
            db=db, client_id=client_id, conversation_id=conversation_id
        )
        state = None

    # 2. Pending intent: first allow a short reply such as "buy" or "I want
    # to buy one" to resolve the missing intent. If it is a new topic, clear
    # the old clarification and continue through the normal pipeline.
    if state and state.pending_clarification == "intent":
        clarification_result = resolve_intent_clarification(
            user_reply=user_message,
            entity_name=state.entity,
            config=config,
        )
        if clarification_result.get("status") == "matched":
            clear_persistent_state(
                db=db, client_id=client_id, conversation_id=conversation_id
            )
            result = clarification_result
            result["parameters"] = {}
            result["matched_keywords"] = {}
            result["additional_terms"] = []
            return _dispatch_matched_action(
                result, user_message, capabilities, config, client_name,
                conversation_id, db, client_id,
            )

        faq_interruption = (
            _run_faq(user_message, config, capabilities)
            if _is_informational_faq_question(user_message)
            and not _is_transactional_search_request(user_message, config)
            else None
        )
        candidate = process_user_input(user_message, config)
        is_new_topic = bool(
            candidate.get("entity") or candidate.get("entities")
            or _UNSUPPORTED_ACTION_TERMS.search(user_message)
            or ("?" in user_message and _normalize_for_flow(user_message) not in _NON_LOCATION_REPLIES)
        )
        if faq_interruption is not None:
            clear_persistent_state(
                db=db, client_id=client_id, conversation_id=conversation_id
            )
            return faq_interruption
        if is_new_topic:
            clear_persistent_state(
                db=db, client_id=client_id, conversation_id=conversation_id
            )
            state = None
        else:
            return clarification_result

    # 3. FAQ lookup runs before broad action matching so informational questions
    # such as "How do I buy a franchise?" do not accidentally start a search.
    # Explicit transactional searches still go straight to the action engine.
    if (
        _is_informational_faq_question(user_message)
        and not _is_transactional_search_request(user_message, config)
    ):
        faq_result = _run_faq(user_message, config, capabilities)
        if faq_result is not None:
            return faq_result

    # 4. Classify the remaining request against configured entities and intents.
    result = process_user_input(user_message, config)

    # 5. If an actionable configured intent is found, execute it immediately.
    if result.get("status") == "matched":
        return _dispatch_matched_action(
            result, user_message, capabilities, config, client_name,
            conversation_id, db, client_id,
        )

    # An explicit unsupported verb should not be answered by a loosely related
    # knowledge chunk; be transparent that the requested operation is not wired.
    if result.get("status") == "intent_not_found" and _UNSUPPORTED_ACTION_TERMS.search(user_message):
        return build_unsupported_action_response(config)

    # 6. Client-specific document knowledge is a fallback after actions/FAQ.
    knowledge_enabled = capabilities.get("document_knowledge", False)
    if knowledge_enabled and result.get("status") in {"entity_not_found", "intent_not_found"}:
        knowledge_result = dispatch_action(
            action="answer_from_knowledge",
            payload={
                "db": db,
                "client_id": client_id,
                "query": user_message,
            },
            registry=ACTION_HANDLERS,
        )
        if knowledge_result.get("status") == "knowledge_found":
            return knowledge_result

    # 7. Give a clear unsupported-action response for unknown entities or
    # explicit unsupported verbs; otherwise ask a focused clarification.
    if result.get("status") == "entity_not_found":
        return build_unsupported_action_response(config)

    if result.get("status") in {"intent_not_found", "clarification_required", "multiple_entities"}:
        clarification_state = ConversationState(
            client_name=client_name,
            conversation_id=conversation_id,
            pending_clarification="intent",
            entity=result.get("entity"),
            matched_intents=result.get("matched_intents", []),
            original_message=user_message,
        )
        save_persistent_state(db=db, client_id=client_id, state=clarification_state)

    return result
