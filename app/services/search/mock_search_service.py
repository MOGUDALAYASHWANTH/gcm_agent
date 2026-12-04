
import json
from pathlib import Path


DATA_FILE = Path(__file__).with_name("mock_listings.json")


def load_mock_listings() -> list[dict]:
    """Load temporary BizworldUSA listing data."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Mock listing data not found: {DATA_FILE}"
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    return data.get("listings", [])


def search_listings(
    entity: str,
    intent: str,
    location: str | None = None,
    limit: int = 10,
    price_min: float | None = None,
    price_max: float | None = None,
) -> dict:
    """Search temporary BizworldUSA listings."""

    if not entity or not entity.strip():
        raise ValueError("Entity is required")

    if not intent or not intent.strip():
        raise ValueError("Intent is required")

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    listings = load_mock_listings()

    results = [
        listing
        for listing in listings
        if listing["entity"].lower() == entity.lower()
        and intent.upper() in listing["supported_intents"]
    ]

    if location and location.strip():
        location_term = location.strip().lower()
        results = [
            listing
            for listing in results
            if location_term in listing["city"].lower()
            or location_term in listing["state"].lower()
            or location_term in listing["country"].lower()
        ]

    if price_min is not None:
        results = [listing for listing in results if float(listing.get("price", 0)) >= price_min]
    if price_max is not None:
        results = [listing for listing in results if float(listing.get("price", 0)) <= price_max]

    total_count = len(results)

    return {
        "source": "MOCK_BIZWORLDUSA",
        "entity": entity,
        "intent": intent.upper(),
        "location": location,
        "total_count": total_count,
        "results": results[:limit],
        "has_more": total_count > limit,
    }
