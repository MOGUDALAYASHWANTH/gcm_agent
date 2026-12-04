"""Fast, configuration-driven FAQ matching for natural-language questions.

No network or LLM call is made here. The matcher compares normalized words,
curated synonym groups, question examples and category context against the
client's approved FAQ catalogue.
"""

from __future__ import annotations

import math
import re
from collections import Counter, OrderedDict
from difflib import SequenceMatcher
from typing import Any

from app.services.intelligence.text_normalizer import normalize_text


_STOP_WORDS = set("""
what why who whom whose when where which how can could do does did is are was were
will would should may might must i me my we us you your they their he she it this
that these those a an the to for of on in at with from by about and or but as be
been being am have has had having please tell explain give get want need interested
looking find show search see use using used there here much many more most some any
all other another into onto than then them its our your if happen happens happening
""".split())

_SYNONYMS = {
    "advert": "advertisement", "ad": "advertisement", "ads": "advertisement",
    "advertisements": "advertisement", "advertise": "marketing",
    "advertising": "marketing", "promote": "marketing", "promotion": "marketing",
    "fees": "fee", "charges": "fee", "charge": "fee", "costs": "fee",
    "cost": "fee", "pricing": "fee",
    "purchase": "buy", "purchasing": "buy", "acquire": "buy", "sale": "sell",
    "acquiring": "buy", "bought": "buy", "buying": "buy",
    "selling": "sell", "sellers": "seller", "sold": "sell",
    "buyers": "buyer", "brokers": "broker", "brokerage": "broker",
    "franchises": "franchise", "franchisor": "franchise",
    "franchisors": "franchise", "intermediaries": "intermediary",
    "agents": "agent", "services": "service", "opportunities": "opportunity",
    "registering": "register", "registered": "register",
    "registration": "register", "signup": "register", "sign-up": "register",
    "activated": "activate", "activation": "activate", "confirmation": "activate",
    "confirm": "activate", "verify": "activate",
    "forgotten": "password", "forgot": "password", "forget": "password", "reset": "password",
    "renewal": "renew", "renewed": "renew", "extend": "renew",
    "cancelled": "cancel", "cancellation": "cancel", "cancelling": "cancel",
    "refunds": "refund", "reimburse": "refund",
    "payments": "payment", "pay": "payment", "paid": "payment", "paying": "payment",
    "publish": "post", "publishing": "post", "submitted": "post", "submit": "post",
    "updated": "edit", "update": "edit", "modify": "edit", "modified": "edit",
    "photos": "photo", "pictures": "photo", "images": "photo",
    "videos": "video", "clips": "clip", "lawyer": "attorney", "lawyers": "attorney",
    "cpa": "accountant", "accountants": "accountant",
    "secured": "security", "securely": "security", "members": "member",
    "membership": "member", "locations": "location", "geographical": "location",
    "geographic": "location", "areas": "location", "businesses": "business",
    "companies": "business", "profits": "profit", "earnings": "profit",
    "terms": "term", "conditions": "condition", "subscriptions": "subscription",
    "packages": "package", "levels": "level", "duration": "time",
    "periods": "time", "expires": "expiry", "expiry": "expiry",
}

_PHRASE_SYNONYMS = (
    (r"\bnon[ -]disclosure agreement\b", " nda "),
    (r"\bconfidential agreement\b", " nda "),
    (r"\bconfidentiality agreement\b", " nda "),
    (r"\bdue diligence\b", " duediligence "),
    (r"\bfair market value\b", " fairmarketvalue "),
    (r"\bbusiness banner advertisement\b", " banneradvertisement "),
    (r"\bbanner ad(?:vertisement)?\b", " banneradvertisement "),
    (r"\bsign up\b", " register "),
    (r"\bsign-up\b", " register "),
    (r"\bcreate (?:an? )?account\b", " register "),
    (r"\bopen (?:an? )?account\b", " register "),
    (r"\blog in\b", " login "),
    (r"\bsign in\b", " login "),
    (r"\bmore than one\b", " multiple "),
    (r"\basking price\b", " price "),
    (r"\bpurchase price\b", " price "),
    (r"\bsale price\b", " price "),
)

_CATEGORY_HINTS = {
    "buyer_services": {"buyer", "buy", "buying"},
    "buying_a_business": {"buyer", "buy", "buying"},
    "seller_services": {"seller", "sell", "selling"},
    "selling_a_business": {"seller", "sell", "selling"},
    "broker_services": {"broker", "brokerage"},
    "franchise_services": {"franchise", "franchisor"},
    "intermediary_services": {"intermediary"},
    "banner_advertising": {"banner", "banneradvertisement"},
    "subscription_packages": {"package", "subscription"},
}

_DEFAULT_CATEGORY_BONUS = {
    # A general question about the company should prefer the general-user
    # explanation over a role-specific variant when no role was specified.
    "general_user": 0.10,
}


def _canonical_tokens(value: str) -> list[str]:
    text = (value or "").lower()
    for pattern, replacement in _PHRASE_SYNONYMS:
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    tokens: list[str] = []
    for token in text.split():
        token = _SYNONYMS.get(token, token)
        if token.endswith("ies") and len(token) > 5:
            token = token[:-3] + "y"
        elif token.endswith("s") and len(token) > 4 and not token.endswith(("ss", "us")):
            token = token[:-1]
        if token and token not in _STOP_WORDS and len(token) > 1:
            tokens.append(token)
    return tokens



def _answer_similarity(left: str, right: str) -> float:
    a = normalize_text(left or "")
    b = normalize_text(right or "")
    if a == b:
        return 1.0
    # SequenceMatcher is order-sensitive; take the symmetric maximum so
    # equivalent source answers with different wording are treated fairly.
    return max(
        SequenceMatcher(None, a, b).ratio(),
        SequenceMatcher(None, b, a).ratio(),
    )


def _category_bonus(query_tokens: set[str], category: str) -> float:
    hints = _CATEGORY_HINTS.get(category, set())
    if hints and query_tokens.intersection(hints):
        return 0.16
    return _DEFAULT_CATEGORY_BONUS.get(category, 0.0)


_FAQ_INDEX_CACHE: OrderedDict[int, tuple[list[dict], dict[str, float], list[dict]]] = OrderedDict()
_FAQ_INDEX_CACHE_SIZE = 16


def _get_faq_index(faqs: list[dict]) -> tuple[dict[str, float], list[dict]]:
    """Prepare and cache the client FAQ index; the loaded config list is stable."""
    cache_key = id(faqs)
    cached = _FAQ_INDEX_CACHE.get(cache_key)
    if cached is not None and cached[0] is faqs:
        _FAQ_INDEX_CACHE.move_to_end(cache_key)
        return cached[1], cached[2]

    prepared: list[dict] = []
    document_frequency: Counter[str] = Counter()
    for faq in faqs:
        if not isinstance(faq, dict) or faq.get("enabled", True) is False:
            continue
        examples = faq.get("question_examples", [])
        question = str(faq.get("question", ""))
        if not question:
            legacy_keywords = faq.get("keywords", [])
            question = max(
                [str(x) for x in legacy_keywords if isinstance(x, str)],
                key=len,
                default="",
            )
        example_texts = [str(x) for x in examples if isinstance(x, str)]
        tokens = set(_canonical_tokens(" ".join([question] + example_texts)))
        if not question or not faq.get("answer") or not tokens:
            continue
        document_frequency.update(tokens)
        prepared.append({
            "faq": faq,
            "tokens": tokens,
            "question_norm": normalize_text(question),
            "example_norms": tuple(normalize_text(x) for x in example_texts),
        })

    total = max(1, len(prepared))
    weights = {
        token: math.log((total + 1) / (frequency + 1)) + 1.0
        for token, frequency in document_frequency.items()
    }
    for item in prepared:
        item["token_weight_total"] = sum(weights.get(token, 1.0) for token in item["tokens"])

    _FAQ_INDEX_CACHE[cache_key] = (faqs, weights, prepared)
    _FAQ_INDEX_CACHE.move_to_end(cache_key)
    while len(_FAQ_INDEX_CACHE) > _FAQ_INDEX_CACHE_SIZE:
        _FAQ_INDEX_CACHE.popitem(last=False)
    return weights, prepared


def _score_candidate(
    query_tokens: set[str],
    normalized_query: str,
    prepared: dict,
    weights: dict[str, float],
) -> tuple[float, list[str], bool]:
    faq_tokens = prepared["tokens"]
    overlap = query_tokens.intersection(faq_tokens)
    if not overlap:
        return 0.0, [], False

    total_query_weight = sum(weights.get(token, 1.0) for token in query_tokens) or 1.0
    total_faq_weight = prepared["token_weight_total"] or 1.0
    overlap_weight = sum(weights.get(token, 1.0) for token in overlap)
    query_coverage = overlap_weight / total_query_weight
    faq_coverage = overlap_weight / total_faq_weight
    f1 = (2 * query_coverage * faq_coverage / (query_coverage + faq_coverage)) if (query_coverage + faq_coverage) else 0.0

    exact = (
        normalized_query == prepared["question_norm"]
        or normalized_query in prepared["example_norms"]
    )
    category = str(prepared["faq"].get("category", ""))
    score = (0.62 * query_coverage) + (0.28 * f1) + _category_bonus(query_tokens, category)
    if exact:
        score = 0.90 + _category_bonus(query_tokens, category)
    return min(score, 1.0), sorted(overlap), exact

def match_faq(user_message: str, config: dict) -> dict:
    """Return a grounded FAQ answer only when the best match is sufficiently clear."""
    normalized_text = normalize_text(user_message or "")
    query_tokens = set(_canonical_tokens(normalized_text))

    if not query_tokens:
        return {"status": "faq_not_found"}

    # These source topics are intentionally disabled pending policy review.
    # Do not let a weaker unrelated FAQ answer a question about them.
    if "password" in query_tokens:
        return {"status": "faq_not_found"}
    if query_tokens.intersection({"package", "subscription"}):
        return {"status": "faq_not_found"}

    faq_config = config.get("knowledge_base", {})
    faqs = faq_config.get("faqs", [])
    if not isinstance(faqs, list) or not faqs:
        return {"status": "faq_not_found"}

    weights, prepared_faqs = _get_faq_index(faqs)
    if not prepared_faqs:
        return {"status": "faq_not_found"}

    scored: list[dict[str, Any]] = []
    for prepared in prepared_faqs:
        score, matched_tokens, exact = _score_candidate(
            query_tokens, normalized_text, prepared, weights
        )
        if score <= 0:
            continue
        scored.append({
            "faq": prepared["faq"], "score": score,
            "matched_tokens": matched_tokens, "exact": exact,
        })

    if not scored:
        return {"status": "faq_not_found"}

    scored.sort(key=lambda item: item["score"], reverse=True)
    for item in scored[:20]:
        if not item.get("exact"):
            sequence = SequenceMatcher(
                None, normalized_text,
                normalize_text(item["faq"].get("question", "")),
            ).ratio()
            item["score"] = min(1.0, item["score"] + (0.10 * sequence))
    scored.sort(key=lambda item: item["score"], reverse=True)
    if len(query_tokens) == 1 and not any(item.get("exact") for item in scored):
        return {"status": "faq_not_found"}
    minimum_score = float(faq_config.get("minimum_score", 0.43))
    if scored[0]["score"] < minimum_score:
        return {"status": "faq_not_found"}

    best = scored[0]
    explicit_category_context = any(
        query_tokens.intersection(hints) for hints in _CATEGORY_HINTS.values()
    )

    exact_matches = [item for item in scored if item.get("exact")]
    if exact_matches:
        # A verbatim or explicitly configured natural-language example should
        # outrank broad token-overlap candidates.
        if explicit_category_context:
            hinted = [
                item for item in exact_matches
                if query_tokens.intersection(_CATEGORY_HINTS.get(item["faq"].get("category", ""), set()))
            ]
            if hinted:
                exact_matches = hinted
        elif any(item["faq"].get("category") == "general_user" for item in exact_matches):
            exact_matches = [item for item in exact_matches if item["faq"].get("category") == "general_user"]
        best = exact_matches[0]
        competing = [item for item in exact_matches[1:] if item is not best]
    else:
        # Without role context, prefer a general-user answer for broad company
        # questions when it is a near-equal lexical match.
        if not explicit_category_context:
            general_candidates = [
                item for item in scored
                if item["faq"].get("category") == "general_user"
                and best["score"] - item["score"] <= 0.15
            ]
            if general_candidates:
                best = general_candidates[0]
        competing = [
            item for item in scored
            if item is not best and best["score"] - item["score"] <= float(faq_config.get("ambiguity_margin", 0.07))
        ]

    # If close candidates have effectively the same approved answer, they are
    # duplicates from different topic documents; return one, not a false ambiguity.
    materially_different = [
        item for item in competing
        if _answer_similarity(best["faq"].get("answer", ""), item["faq"].get("answer", "")) < 0.72
    ]
    if materially_different:
        categories = list(dict.fromkeys(
            [str(best["faq"].get("category", ""))]
            + [str(item["faq"].get("category", "")) for item in materially_different]
        ))
        return {
            "status": "faq_ambiguous",
            "intent": "FAQ",
            "action": "clarify_faq",
            "message": _build_ambiguity_message(categories),
            "candidate_faq_ids": [best["faq"].get("id")] + [x["faq"].get("id") for x in materially_different],
        }

    faq = best["faq"]
    return {
        "status": "faq_matched",
        "faq_id": faq.get("id"),
        "faq_category": faq.get("category"),
        "source_document": faq.get("source_document"),
        "intent": "FAQ",
        "action": "answer_faq",
        "message": faq.get("answer", ""),
        "confidence": round(best["score"], 3),
        "matched_keywords": best["matched_tokens"],
    }


def _build_ambiguity_message(categories: list[str]) -> str:
    labels = {
        "buyer_services": "buying a business",
        "buying_a_business": "buying a business",
        "seller_services": "selling a business",
        "selling_a_business": "selling a business",
        "broker_services": "broker services",
        "franchise_services": "franchise services",
        "intermediary_services": "intermediary services",
        "banner_advertising": "banner advertising",
        "subscription_packages": "subscription packages",
        "general_user": "general website information",
    }
    options = list(dict.fromkeys(labels.get(category, category.replace("_", " ")) for category in categories if category))
    if len(options) >= 2:
        return "Are you asking about " + " or ".join(options[:3]) + "?"
    return "Could you clarify which BizWorldUSA service or topic you mean?"
