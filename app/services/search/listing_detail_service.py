"""Retrieve a listing from the configured listing repository.

The current implementation uses the mock repository. A live BizWorldUSA
adapter can replace this lookup later without changing the action contract.
"""
from __future__ import annotations

from app.services.search.mock_search_service import load_mock_listings


def get_listing_by_id(listing_id: str) -> dict | None:
    if not listing_id:
        return None
    for listing in load_mock_listings():
        if str(listing.get("listing_id", "")).casefold() == str(listing_id).casefold():
            return listing
    return None


def get_listings_by_ids(listing_ids: list[str]) -> list[dict]:
    found = []
    for listing_id in listing_ids:
        listing = get_listing_by_id(listing_id)
        if listing is not None:
            found.append(listing)
    return found
