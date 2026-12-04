"""Lightweight, configuration-friendly extraction of search parameters.

This module deliberately extracts explicit parameters from natural language
without requiring the visitor to follow a fixed sentence template.
"""

from __future__ import annotations

import re

from app.services.intelligence.text_normalizer import normalize_text


_LOCATION_STOP_WORDS = (
    "for", "under", "below", "above", "over", "with", "without",
    "and", "but", "that", "which", "where", "priced", "price",
)
_LOCATION_PATTERN = re.compile(
    r"\b(?:located\s+in|based\s+in|in|near|around)\s+"
    r"([A-Za-z][A-Za-z0-9 .,'-]{1,70})",
    re.IGNORECASE,
)
_PRICE_MAX_PATTERN = re.compile(
    r"\b(?:under|below|less\s+than|up\s+to|maximum\s+of|max(?:imum)?)\s+"
    r"(\$?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|m|million|thousand)?)",
    re.IGNORECASE,
)
_PRICE_MIN_PATTERN = re.compile(
    r"\b(?:over|above|more\s+than|at\s+least|minimum\s+of|min(?:imum)?)\s+"
    r"(\$?\s*\d[\d,]*(?:\.\d+)?\s*(?:k|m|million|thousand)?)",
    re.IGNORECASE,
)


def _parse_money(value: str) -> float:
    cleaned = value.lower().replace("$", "").replace(",", "").strip()
    multiplier = 1
    if cleaned.endswith(("million", "m")):
        multiplier = 1_000_000
        cleaned = cleaned.removesuffix("million").removesuffix("m").strip()
    elif cleaned.endswith(("thousand", "k")):
        multiplier = 1_000
        cleaned = cleaned.removesuffix("thousand").removesuffix("k").strip()
    return float(cleaned) * multiplier


def extract_location(text: str) -> str | None:
    """Extract an explicitly stated location such as Dallas or California."""
    if not isinstance(text, str) or not text.strip():
        return None

    match = _LOCATION_PATTERN.search(text)
    if not match:
        return None

    candidate = match.group(1).strip(" ,.-")
    lowered = candidate.lower()

    # Stop at a later clause/parameter so "Dallas under $500k" stays Dallas.
    for stop_word in _LOCATION_STOP_WORDS:
        boundary = re.search(rf"\b{re.escape(stop_word)}\b", lowered)
        if boundary:
            candidate = candidate[:boundary.start()].strip(" ,.-")
            lowered = candidate.lower()

    candidate = re.sub(r"\s+", " ", candidate).strip(" ,.-")
    if not candidate or candidate.lower() in {"me", "here", "there"}:
        return None

    # Keep common state abbreviations uppercase; title-case ordinary names.
    if re.fullmatch(r"[A-Za-z]{2}", candidate):
        return candidate.upper()
    parts = [part.strip() for part in candidate.split(",")]
    return ", ".join(part.upper() if re.fullmatch(r"[A-Za-z]{2}", part) else part.title() for part in parts)



def _format_location(candidate: str) -> str | None:
    candidate = re.sub(r"\s+", " ", candidate).strip(" ,.-")
    if not candidate or candidate.lower() in {"me", "here", "there", "yes", "yeah", "yep", "okay", "ok", "sure"}:
        return None
    if re.fullmatch(r"[A-Za-z]{2}", candidate):
        return candidate.upper()
    parts = [part.strip() for part in candidate.split(",")]
    return ", ".join(
        part.upper() if re.fullmatch(r"[A-Za-z]{2}", part) else part.title()
        for part in parts
    )


def extract_clarification_value(text: str, field: str = "location") -> str | None:
    """Extract just the requested value from a natural clarification reply.

    Handles short replies ("California"), acknowledgements ("Yes, California")
    and labelled replies ("Yes, the location is California"). It deliberately
    returns None for acknowledgement-only messages instead of treating "yes" as
    a location.
    """
    if not isinstance(text, str) or not text.strip():
        return None

    if field != "location":
        # Keep this helper extensible while using the parameter extractors that
        # already exist for price/budget fields.
        params = extract_request_parameters(text)
        return params.get(field)

    explicit = extract_location(text)
    if explicit:
        return explicit

    candidate = re.sub(r"\s+", " ", text).strip(" ,.-")
    # Remove conversational acknowledgement and common ways of introducing
    # the requested place, without discarding the place itself.
    prefixes = (
        r"^(?:yes|yeah|yep|sure|okay|ok|alright|right|please)[,\s-]+",
        r"^(?:the\s+)?(?:location|city|state|area|region)\s*(?:is|would\s+be|:|=)\s*",
        r"^(?:i\s+am|i'm|im|we\s+are|we're|were)\s+(?:located\s+)?in\s+",
        r"^(?:i\s+prefer|i\s+would\s+prefer|we\s+prefer|use|go\s+with|let's\s+do)\s+",
        r"^(?:in|near|around|at)\s+",
    )
    changed = True
    while changed:
        changed = False
        for pattern in prefixes:
            updated = re.sub(pattern, "", candidate, count=1, flags=re.IGNORECASE)
            if updated != candidate:
                candidate = updated.strip(" ,.-")
                changed = True

    # A clarification may include more than one value: keep the location here
    # and let extract_request_parameters collect budget/price filters separately.
    lowered = candidate.lower()
    for stop_word in _LOCATION_STOP_WORDS:
        boundary = re.search(rf"\b{re.escape(stop_word)}\b", lowered)
        if boundary:
            candidate = candidate[:boundary.start()].strip(" ,.-")
            lowered = candidate.lower()
    candidate = re.sub(r"[,\s]+(?:please|thanks|thank\s+you|that'?s\s+all)[.!?]*$", "", candidate, flags=re.IGNORECASE)
    # A bare confirmation is not a place. Also reject a sentence that still
    # looks like a new question/request rather than a location value.
    if not candidate or re.fullmatch(r"(?:yes|yeah|yep|sure|okay|ok|alright|no|thanks|thank you)[.!?]*", candidate, re.IGNORECASE):
        return None
    if re.search(r"\b(?:can you|could you|i want|i need|show me|find me|help me)\b", candidate, re.IGNORECASE):
        return None
    return _format_location(candidate)

def extract_request_parameters(text: str) -> dict:
    """Return explicit parameters that can be passed to action handlers."""
    parameters: dict = {}
    location = extract_location(text)
    if location:
        parameters["location"] = location

    price_max_match = _PRICE_MAX_PATTERN.search(text or "")
    if price_max_match:
        raw_value = price_max_match.group(1).strip()
        parameters["price_max_text"] = raw_value
        parameters["price_max"] = _parse_money(raw_value)

    price_min_match = _PRICE_MIN_PATTERN.search(text or "")
    if price_min_match:
        raw_value = price_min_match.group(1).strip()
        parameters["price_min_text"] = raw_value
        parameters["price_min"] = _parse_money(raw_value)

    return parameters


def extract_additional_terms(
    normalized_text: str,
    matched_keywords: list[str] | None = None,
) -> list[str]:
    """Keep meaningful query terms for future filters/adapters."""
    ignored = {
        "i", "im", "ive", "me", "my", "we", "us", "you", "your",
        "a", "an", "the", "to", "for", "of", "in", "on", "at",
        "and", "or", "but", "with", "near", "around", "within",
        "want", "would", "like", "need", "please", "can", "could",
        "show", "find", "search", "looking", "look", "see", "explore",
        "buy", "buying", "purchase", "purchasing", "acquire", "acquiring",
        "sell", "selling", "sale", "list", "listing", "get", "getting",
        "under", "below", "above", "over", "maximum", "less", "than",
        "is", "are", "was", "were", "am", "be", "been", "being",
    }
    for phrase in matched_keywords or []:
        ignored.update(normalize_text(phrase).split())

    return [
        token for token in normalized_text.split()
        if token not in ignored and not token.isdigit()
    ]
