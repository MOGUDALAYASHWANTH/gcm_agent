from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ConversationState:
    """Persisted clarification and recent listing context for one conversation."""

    client_name: str
    conversation_id: str
    pending_clarification: Optional[str] = None
    entity: Optional[str] = None
    matched_intents: list[str] = field(default_factory=list)
    original_message: Optional[str] = None
    last_search_context: Optional[dict[str, Any]] = None
