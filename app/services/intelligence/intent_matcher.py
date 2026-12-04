import re


NEGATION_WORDS = {"not", "never", "no", "neither", "nor"}
NEGATION_PHRASES = {
    "don t", "doesn t", "didn t", "can t", "won t", "wouldn t",
    "shouldn t", "do not", "does not", "did not", "cannot",
    "not interested",
}
CONTRAST_WORDS = {"but", "however", "instead"}


def contains_keyword(text: str, keyword: str) -> bool:
    pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
    return re.search(pattern, text) is not None


def is_negated_keyword(text: str, keyword: str) -> bool:
    pattern = r"(?<!\w)" + re.escape(keyword.lower()) + r"(?!\w)"
    match = re.search(pattern, text)
    if not match:
        return False

    prefix = text[:match.start()]
    clauses = re.split(r"\b(?:but|however|instead)\b", prefix)
    words = clauses[-1].strip().split()
    if any(contains_keyword(clauses[-1], phrase) for phrase in NEGATION_PHRASES):
        return True
    return any(word in NEGATION_WORDS for word in words)


def find_keyword_matches(text: str, keywords: list[str]) -> list[str]:
    """Find complete keyword/phrase matches, preferring longer phrases."""
    matches = []
    for keyword in keywords:
        keyword = str(keyword).lower().strip()
        if not keyword:
            continue
        pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
        for match in re.finditer(pattern, text):
            matches.append({
                "keyword": keyword,
                "start": match.start(),
                "end": match.end(),
                "length": len(keyword),
            })

    matches.sort(key=lambda item: (item["length"], item["end"] - item["start"]), reverse=True)
    selected = []
    for match in matches:
        if not any(
            match["start"] < existing["end"] and match["end"] > existing["start"]
            for existing in selected
        ):
            selected.append(match)
    return [item["keyword"] for item in selected]


def get_intent_match_details(normalized_text: str, entity_name: str, config: dict) -> list[dict]:
    """Return scored intent candidates, including config-defined synonyms."""
    entity_config = config.get("entities", {}).get(entity_name)
    if not entity_config:
        return []

    candidates = []
    for intent_name, intent_config in entity_config.get("intents", {}).items():
        keywords = list(intent_config.get("keywords", []))
        keywords.extend(intent_config.get("synonyms", []))
        matched = find_keyword_matches(normalized_text, keywords)
        valid = [word for word in matched if not is_negated_keyword(normalized_text, word)]
        if not valid:
            continue

        best = max(valid, key=lambda word: (len(word.split()), len(word)))
        candidates.append({
            "intent": intent_name,
            "matched_keywords": valid,
            "best_keyword": best,
            "priority": int(intent_config.get("priority", 0)),
            "score": (
                int(intent_config.get("priority", 0)),
                len(best.split()),
                len(best),
            ),
        })

    return sorted(candidates, key=lambda item: item["score"], reverse=True)


def match_intents(normalized_text: str, entity_name: str, config: dict) -> list[str]:
    """Return all valid intents, ordered by configured specificity."""
    return [
        item["intent"]
        for item in get_intent_match_details(normalized_text, entity_name, config)
    ]
