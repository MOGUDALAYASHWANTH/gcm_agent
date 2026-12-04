"""Conversation-aware listing detail action."""
from __future__ import annotations

import re

from app.services.search.listing_detail_service import get_listing_by_id


_ORDINALS = {
    "first": 1, "1st": 1, "one": 1,
    "second": 2, "2nd": 2, "two": 2,
    "third": 3, "3rd": 3, "three": 3,
    "fourth": 4, "4th": 4, "four": 4,
    "fifth": 5, "5th": 5, "five": 5,
    "last": -1,
}
_DETAIL_CUES = re.compile(
    r"\b(?:tell me more|tell me about|more details?|details? about|details? of|description|describe|explain|can you explain|more information|"
    r"what is the price|what's the price|its price|price of|cost of|how much|asking price|listed price|"
    r"revenue|sales|profit|cash flow|where is it|where is this|"
    r"address|owner financing|financing details|business details|"
    r"this listing|that listing|this one|that one|first listing|second listing|first one|second one|"
    r"third listing|last listing|third one|last one|listing number|number \d+|first|second|third|fourth|fifth|last)\b",
    re.IGNORECASE,
)
_FIELD_CUES = {
    "price": re.compile(r"\b(price|cost|asking|listed|how much)\b", re.I),
    "location": re.compile(r"\b(where|location|located|address|city|state)\b", re.I),
    "revenue": re.compile(r"\b(revenue|sales|turnover)\b", re.I),
    "profit": re.compile(r"\b(profit|cash flow|earnings|ebitda)\b", re.I),
    "financing": re.compile(r"\b(financ|loan|mortgage)\b", re.I),
}


def is_listing_detail_request(message: str, has_search_context: bool) -> bool:
    """Only route detail-like follow-ups when a previous search exists."""
    return bool(
        has_search_context
        and isinstance(message, str)
        and _DETAIL_CUES.search(message)
    )


def _resolve_position(message: str, listing_ids: list[str]) -> str | None:
    lowered = message.lower()
    match = re.search(
        r"\b(first|1st|one|second|2nd|two|third|3rd|three|fourth|4th|fourth|"
        r"fifth|5th|last)(?:\s+(?:listing|one|business))?\b|"
        r"\b(?:listing\s+)?number\s+(\d+)\b",
        lowered,
    )
    if not match:
        return None

    if match.group(2):
        position = int(match.group(2))
    else:
        word = next((part for part in match.group(0).split() if part in _ORDINALS), None)
        if not word:
            return None
        position = _ORDINALS[word]

    if position == -1:
        return listing_ids[-1] if listing_ids else None
    if 1 <= position <= len(listing_ids):
        return listing_ids[position - 1]
    return None


def _resolve_named_listing(message: str, listing_ids: list[str]) -> str | None:
    """Resolve a listing when the visitor names its city or listing title."""
    normalized = re.sub(r"[^a-z0-9 ]+", " ", message.lower())
    normalized = re.sub(r"\\s+", " ", normalized).strip()
    matches = []
    for listing_id in listing_ids:
        listing = get_listing_by_id(listing_id)
        if not listing:
            continue
        candidates = [
            str(listing.get("city", "")).lower(),
            str(listing.get("title", "")).lower(),
        ]
        if any(
            candidate and re.search(
                r"(?<![a-z0-9])" + re.escape(candidate) + r"(?![a-z0-9])",
                normalized,
            )
            for candidate in candidates
        ):
            matches.append(listing_id)
    return matches[0] if len(matches) == 1 else None


def _format_price(value) -> str:
    try:
        return f"${float(value):,.0f}"
    except (TypeError, ValueError):
        return str(value)


def _format_listing(listing: dict) -> str:
    """Compose a factual summary from whichever fields the listing contains."""
    title = listing.get("title") or "This business listing"
    place = ", ".join(
        str(value) for value in (
            listing.get("city"), listing.get("state"), listing.get("country")
        ) if value
    )
    parts = [f"{title}."]
    if listing.get("description"):
        parts.append(str(listing["description"]).strip())
    if place:
        parts.append(f"It is located in {place}.")
    elif listing.get("address"):
        parts.append(f"The listed address is {listing['address']}.")

    price = next(
        (
            listing[field]
            for field in ("price", "asking_price", "listed_price")
            if listing.get(field) is not None
        ),
        None,
    )
    if price is not None:
        parts.append(f"The listed price is {_format_price(price)}.")

    detail_labels = {
        "business_type": "Business type",
        "industry": "Industry",
        "year_established": "Year established",
        "employees": "Employees",
        "annual_revenue": "Annual revenue",
        "revenue": "Revenue",
        "profit": "Profit",
        "cash_flow": "Cash flow",
        "square_feet": "Building size",
        "property_type": "Property type",
        "franchise_fee": "Franchise fee",
        "royalty_rate": "Royalty rate",
        "fuel_volume": "Fuel volume",
        "financing_available": "Financing available",
        "financing": "Financing",
    }
    for field, label in detail_labels.items():
        value = listing.get(field)
        if value is not None:
            parts.append(f"{label}: {value}.")

    has_revenue = (
        listing.get("annual_revenue") is not None
        or listing.get("revenue") is not None
    )
    has_profit = (
        listing.get("profit") is not None
        or listing.get("cash_flow") is not None
    )
    missing = []
    if not has_revenue:
        missing.append("annual revenue")
    if not has_profit:
        missing.append("profit or cash-flow")
    if len(missing) == 2:
        parts.append(
            "The current listing information does not include annual revenue, "
            "profit, or cash-flow figures."
        )
    elif missing:
        parts.append(
            f"The current listing information does not include {missing[0]} figures."
        )
    return " ".join(parts)


def handle_describe_listing(payload: dict) -> dict:
    context = payload.get("last_search_context") or {}
    listing_ids = context.get("listing_ids") or []
    message = payload.get("original_query", "")

    if not listing_ids:
        has_previous_search = bool(context)
        message = (
            "Your previous search did not return any listings to describe. "
            "Would you like to try another location or change the search?"
            if has_previous_search
            else "I don't have a recent listing search to refer to yet. "
                 "Please search for a business first, and I can explain any result."
        )
        return {
            "status": "listing_context_missing",
            "entity": context.get("entity"),
            "intent": "DETAILS",
            "action": "describe_listing",
            "message": message,
            "total_count": 0,
            "results": [],
            "source": context.get("source", "MOCK_BIZWORLDUSA"),
        }

    selected_id = _resolve_position(message, listing_ids)
    if not selected_id:
        selected_id = _resolve_named_listing(message, listing_ids)
    if not selected_id:
        selected_id = context.get("selected_listing_id")

    if not selected_id and len(listing_ids) == 1:
        selected_id = listing_ids[0]

    if not selected_id:
        return {
            "status": "clarification_required",
            "entity": context.get("entity"),
            "intent": "DETAILS",
            "action": "describe_listing",
            "message": (
                f"I have {len(listing_ids)} listings from your previous search. "
                "Which one would you like me to explain — the first, second, or another listing?"
            ),
            "total_count": 0,
            "results": [],
            "source": context.get("source", "MOCK_BIZWORLDUSA"),
        }

    listing = get_listing_by_id(selected_id)
    if listing is None:
        return {
            "status": "listing_not_found",
            "entity": context.get("entity"),
            "intent": "DETAILS",
            "action": "describe_listing",
            "message": "I couldn't retrieve that listing from the available listing records. Would you like me to run the search again?",
            "total_count": 0,
            "results": [],
            "source": context.get("source", "MOCK_BIZWORLDUSA"),
        }

    requested_field = next(
        (field for field, pattern in _FIELD_CUES.items() if pattern.search(message)),
        None,
    )
    field_available = {
        "revenue": listing.get("annual_revenue") is not None or listing.get("revenue") is not None,
        "profit": listing.get("profit") is not None or listing.get("cash_flow") is not None,
        "financing": listing.get("financing_available") is not None or listing.get("financing") is not None,
    }
    if requested_field in {"revenue", "profit", "financing"} and not field_available[requested_field]:
        field_labels = {
            "revenue": "annual revenue",
            "profit": "profit or cash-flow",
            "financing": "financing",
        }
        response = (
            f"The current listing record for {listing.get('title', 'this business')} "
            f"does not include {field_labels[requested_field]} information. "
            + _format_listing(listing)
        )
    elif requested_field == "price" and any(
        listing.get(field) is not None for field in ("price", "asking_price", "listed_price")
    ):
        price = next(
            listing[field]
            for field in ("price", "asking_price", "listed_price")
            if listing.get(field) is not None
        )
        response = (
            f"The listed price for {listing.get('title', 'this business')} "
            f"is {_format_price(price)}."
        )
    elif requested_field == "location":
        place = ", ".join(
            str(value) for value in (
                listing.get("city"), listing.get("state"), listing.get("country")
            ) if value
        )
        place = place or listing.get("address")
        response = f"{listing.get('title', 'This business')} is located in {place}." if place else "The location is not included in this listing record."
    else:
        response = _format_listing(listing)

    return {
        "status": "listing_details_found",
        "entity": listing.get("entity") or context.get("entity"),
        "intent": "DETAILS",
        "action": "describe_listing",
        "message": response,
        "total_count": 1,
        "results": [listing],
        "location": context.get("location"),
        "source": context.get("source", "MOCK_BIZWORLDUSA"),
        "selected_listing_id": selected_id,
    }
