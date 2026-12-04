def validate_client_config(config: dict, expected_client: str | None = None) -> bool:
    """Validate a client's entity, intent and FAQ configuration."""
    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")

    client = config.get("client")
    if not isinstance(client, str) or not client.strip():
        raise ValueError("Client name is missing or invalid")
    if expected_client and client.lower() != expected_client.lower():
        raise ValueError("Client name mismatch")

    entities = config.get("entities")
    if not isinstance(entities, dict) or not entities:
        raise ValueError("Entities must be a non-empty object")

    for entity_name, entity_config in entities.items():
        if not isinstance(entity_name, str) or not entity_name.strip():
            raise ValueError("Invalid entity name")
        if not isinstance(entity_config, dict):
            raise ValueError(f"Invalid configuration for entity: {entity_name}")

        entity_keywords = entity_config.get("keywords")
        if not isinstance(entity_keywords, list) or not entity_keywords:
            raise ValueError(f"Entity '{entity_name}' must have keywords")
        if any(not isinstance(x, str) or not x.strip() for x in entity_keywords):
            raise ValueError(f"Entity '{entity_name}' contains an invalid keyword")
        normalized = [x.strip().lower() for x in entity_keywords]
        if len(normalized) != len(set(normalized)):
            raise ValueError(f"Entity '{entity_name}' contains duplicate keywords")

        intents = entity_config.get("intents")
        if not isinstance(intents, dict):
            raise ValueError(f"Intents for entity '{entity_name}' must be an object")
        for intent_name, intent_config in intents.items():
            if not isinstance(intent_name, str) or not intent_name.strip():
                raise ValueError("Invalid intent name")
            if not isinstance(intent_config, dict):
                raise ValueError(f"Invalid configuration for intent '{intent_name}'")
            intent_keywords = intent_config.get("keywords")
            if not isinstance(intent_keywords, list) or not intent_keywords:
                raise ValueError(f"Intent '{intent_name}' must have keywords")
            if any(not isinstance(x, str) or not x.strip() for x in intent_keywords):
                raise ValueError(f"Intent '{intent_name}' contains an invalid keyword")
            normalized_intents = [x.strip().lower() for x in intent_keywords]
            if len(normalized_intents) != len(set(normalized_intents)):
                raise ValueError(f"Intent '{intent_name}' contains duplicate keywords")
            action = intent_config.get("action")
            if not isinstance(action, str) or not action.strip():
                raise ValueError(f"Intent '{intent_name}' must have an action")

    knowledge_base = config.get("knowledge_base", {})
    if not isinstance(knowledge_base, dict):
        raise ValueError("Knowledge base must be an object")
    faqs = knowledge_base.get("faqs", [])
    if not isinstance(faqs, list):
        raise ValueError("FAQs must be a list")

    seen_faq_ids = set()
    for faq in faqs:
        if not isinstance(faq, dict):
            raise ValueError("Each FAQ must be an object")
        faq_id = faq.get("id")
        if not isinstance(faq_id, str) or not faq_id.strip():
            raise ValueError("Each FAQ must have an ID")
        if faq_id in seen_faq_ids:
            raise ValueError(f"Duplicate FAQ ID: {faq_id}")
        seen_faq_ids.add(faq_id)
        if not isinstance(faq.get("question"), str) or not faq["question"].strip():
            raise ValueError(f"FAQ '{faq_id}' must have a question")
        if not isinstance(faq.get("answer"), str) or not faq["answer"].strip():
            raise ValueError(f"FAQ '{faq_id}' must have an answer")
        keywords = faq.get("keywords", [])
        if not isinstance(keywords, list) or any(not isinstance(x, str) or not x.strip() for x in keywords):
            raise ValueError(f"FAQ '{faq_id}' contains invalid keywords")
        examples = faq.get("question_examples", [])
        if not isinstance(examples, list) or any(not isinstance(x, str) or not x.strip() for x in examples):
            raise ValueError(f"FAQ '{faq_id}' contains invalid question examples")
        if "enabled" in faq and not isinstance(faq["enabled"], bool):
            raise ValueError(f"FAQ '{faq_id}' has invalid enabled flag")

    return True
