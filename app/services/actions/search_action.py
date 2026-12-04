import random

from app.services.search.mock_search_service import search_listings


def _entity_label(entity: str) -> str:
    """Return a readable business category label without changing its meaning."""
    return entity.replace("_", " ").strip()


def _select_message(variants: tuple[str, ...], **values: str | int) -> str:
    """Choose a natural wording variant without changing response facts."""
    return random.choice(variants).format(**values)


def handle_search(payload: dict) -> dict:
    """Execute a listing search and phrase its result naturally.

    Wording may vary, but counts, entity, location, result records, action,
    source and clarification state always come from the search result.
    """
    entity = payload.get("entity")
    intent = payload.get("intent")
    parameters = dict(payload.get("parameters") or {})
    location = payload.get("location") or parameters.get("location")
    limit = payload.get("limit", 10)

    if not entity or not intent:
        raise ValueError("Entity and intent are required for listing search")

    result = search_listings(
        entity=entity,
        intent=intent,
        location=location,
        limit=limit,
        price_min=parameters.get("price_min"),
        price_max=parameters.get("price_max"),
    )

    count = result["total_count"]
    entity_label = _entity_label(entity)
    listing_word = "listing" if count == 1 else "listings"
    be_verb = "is" if count == 1 else "are"

    if location is None:
        if count:
            message = _select_message(
                (
                    "I found {count} {entity_label} {listing_word} across the USA. "
                    "Would you like me to narrow the search to a particular location?",
                    "There {be_verb} {count} {entity_label} {listing_word} available to explore nationwide. "
                    "Which location should I focus on?",
                    "I have {count} {entity_label} {listing_word} to show you across the USA. "
                    "Do you have a preferred city or state?",
                    "Good news — I found {count} {entity_label} {listing_word} across the USA. "
                    "What area would you like to explore?",
                    "I can see {count} {entity_label} {listing_word} nationwide. "
                    "Would you like to narrow things down by city or state?",
                ),
                count=count,
                entity_label=entity_label,
                listing_word=listing_word,
                be_verb=be_verb,
            )
            needs_location = True
        else:
            message = _select_message(
                (
                    "I couldn't find any {entity_label} listings in the current search. "
                    "Would you like to try a different search?",
                    "I don't have matching {entity_label} listings to show right now. "
                    "Would you like to explore another option?",
                    "I wasn't able to find any {entity_label} listings for this search. "
                    "Would you like to change what we're looking for?",
                ),
                entity_label=entity_label,
            )
            needs_location = False

    elif count:
        message = _select_message(
            (
                "I found {count} {entity_label} {listing_word} in {location}.",
                "There {be_verb} {count} matching {entity_label} {listing_word} in {location}.",
                "Great, I found {count} {entity_label} {listing_word} for {location}.",
                "Your search returned {count} {entity_label} {listing_word} in {location}.",
                "I can see {count} {entity_label} {listing_word} that match your search in {location}.",
            ),
            count=count,
            entity_label=entity_label,
            listing_word=listing_word,
            be_verb=be_verb,
            location=location,
        )
        needs_location = False

    else:
        message = _select_message(
            (
                "I couldn't find matching {entity_label} listings in {location}. "
                "Would you like to try another location?",
                "I didn't find any {entity_label} listings in {location}. "
                "Should we try a nearby city or a different area?",
                "There aren't any matching {entity_label} listings in {location} in this search. "
                "Would you like to check somewhere else?",
                "I came up empty for {entity_label} listings in {location}. "
                "Would you like to try another location?",
            ),
            entity_label=entity_label,
            location=location,
        )
        needs_location = True

    # Keep the response contract stable. Only the visitor-facing wording varies.
    return {
        "status": "matched",
        "entity": entity,
        "intent": intent.upper(),
        "action": payload.get("action_name", "search_listings"),
        "message": message,
        "total_count": count,
        "results": result["results"],
        "location": location,
        "needs_location": needs_location,
        "source": result["source"],
        "parameters": parameters,
        "matched_keywords": payload.get("matched_keywords", {}),
    }
