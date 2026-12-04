from app.services.actions.faq_action import handle_faq
from app.services.actions.search_action import handle_search
from app.services.actions.knowledge_action import handle_knowledge
from app.services.actions.listing_detail_action import handle_describe_listing


ACTION_HANDLERS = {
    # FAQ
    "answer_faq": handle_faq,

    # Document-based knowledge
    "answer_from_knowledge": handle_knowledge,

    # Conversation-aware listing details
    "describe_listing": handle_describe_listing,

    # Listing search
    "search_listings": handle_search,
    "franchise_look": handle_search,
    "franchise_buy": handle_search,
    "gas_station_look": handle_search,
    "gas_station_buy": handle_search,
}
