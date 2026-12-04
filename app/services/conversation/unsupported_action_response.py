
from app.services.actions.action_registry import ACTION_HANDLERS


INTENT_LABELS = {
    "LOOK": "Find",
    "BUY": "Buy",
    "SELL": "Sell",
}


def build_unsupported_action_response(config: dict) -> dict:
    """
    Build a helpful fallback using only actions actually registered
    and enabled for this client.
    """
    capabilities = config.get("capabilities", {})
    suggestions = []

    if capabilities.get("listing_search", False):
        entities = config.get("entities", {})

        for entity_name, entity_config in entities.items():
            display_name = entity_name.replace("_", " ")

            for intent_name, intent_config in entity_config.get(
                "intents", {}
            ).items():
                action = intent_config.get("action")

                if action not in ACTION_HANDLERS:
                    continue

                verb = INTENT_LABELS.get(intent_name)

                if not verb:
                    continue

                # Make common entity names grammatically readable.
                if display_name == "franchise":
                    subject = "franchises"
                elif display_name == "gas station":
                    subject = "gas stations"
                else:
                    subject = display_name

                suggestion = f"{verb} {subject}"

                if suggestion not in suggestions:
                    suggestions.append(suggestion)

    faq_enabled = capabilities.get("faq", False)

    if faq_enabled:
        suggestions.append(
            "Ask about our services and supported business categories"
        )

    if suggestions:
        action_list = "\n".join(
            f"- {suggestion}" for suggestion in suggestions
        )

        message = (
            "That action isn't integrated yet. "
            "I can currently help you with:\n"
            f"{action_list}\n\n"
            "What would you like to do?"
        )
    else:
        message = (
            "That action isn't integrated yet. "
            "Please try another action supported by this service."
        )

    return {
        "status": "action_not_supported",
        "entity": None,
        "intent": None,
        "action": "suggest_supported_actions",
        "message": message,
        "sources": [],
    }
