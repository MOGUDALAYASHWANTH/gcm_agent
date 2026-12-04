from typing import Optional

from pydantic import BaseModel, Field

from datetime import datetime

from typing import Any


class ChatRequest(BaseModel):

    # Optional for the first message.
    conversation_id: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=36,
    )

    # Used for registered users.
    external_user_id: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    # Used for returning anonymous visitors.
    visitor_session_token: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=512,
    )

    message: str = Field(
        min_length=1,
        max_length=5000,
    )


class ChatResponse(BaseModel):

    conversation_id: Optional[str] = None

    # Returned when an anonymous visitor session is created.
    visitor_session_token: Optional[str] = None

    status: str
    entity: Optional[str] = None
    intent: Optional[str] = None
    action: Optional[str] = None
    message: Optional[str] = None
    matched_intents: Optional[list[str]] = None
    entities: Optional[list[str]] = None


    # Listing search response fields
    total_count: Optional[int] = None
    results: Optional[list[dict[str, Any]]] = None
    location: Optional[str] = None
    source: Optional[str] = None
    needs_location: Optional[bool] = None

    # Knowledge retrieval response fields
    sources: Optional[list[dict[str, Any]]] = None

    # FAQ match metadata (optional; the visitor-facing message remains the answer).
    faq_id: Optional[str] = None
    faq_category: Optional[str] = None
    source_document: Optional[str] = None
    confidence: Optional[float] = None
    matched_keywords: Optional[Any] = None








class MessageHistoryItem(BaseModel):
    message_id: str
    role: str
    message_type: str
    content: str
    created_at: datetime


class ConversationHistoryResponse(BaseModel):
    conversation_id: str
    messages: list[MessageHistoryItem]




class ConversationListItem(BaseModel):
    conversation_id: str
    source_channel: str
    status: str
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime] = None
    last_message_preview: Optional[str] = None
    message_count: int = 0


class ConversationListResponse(BaseModel):
    conversations: list[ConversationListItem]
