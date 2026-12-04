import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ConversationContext
from app.services.conversation.conversation_state import ConversationState


def get_persistent_state(
    db: Session,
    client_id: uuid.UUID,
    client_name: str,
    conversation_id: str,
) -> ConversationState | None:
    """Retrieve clarification and listing context from SQL Server."""
    try:
        conversation_uuid = uuid.UUID(conversation_id)
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid conversation ID")

    context = db.scalar(
        select(ConversationContext).where(
            ConversationContext.clientId == client_id,
            ConversationContext.conversationId == conversation_uuid,
        )
    )
    if context is None:
        return None

    try:
        stored = json.loads(context.matchedIntentsJson or "[]")
    except (json.JSONDecodeError, TypeError):
        stored = []

    # Backward compatibility: older rows stored a bare list of matched intents.
    if isinstance(stored, list):
        matched_intents = stored
        last_search_context = None
    elif isinstance(stored, dict):
        matched_intents = stored.get("matched_intents", [])
        last_search_context = stored.get("last_search_context")
    else:
        matched_intents = []
        last_search_context = None

    if not isinstance(matched_intents, list):
        matched_intents = []
    if not isinstance(last_search_context, dict):
        last_search_context = None

    return ConversationState(
        client_name=client_name,
        conversation_id=conversation_id,
        pending_clarification=context.pendingClarification,
        entity=context.entity,
        matched_intents=matched_intents,
        original_message=context.originalMessage,
        last_search_context=last_search_context,
    )


def save_persistent_state(
    db: Session,
    client_id: uuid.UUID,
    state: ConversationState,
) -> None:
    """Insert/update conversation context. The caller owns the transaction."""
    try:
        conversation_uuid = uuid.UUID(state.conversation_id)
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid conversation ID")

    context = db.scalar(
        select(ConversationContext).where(
            ConversationContext.clientId == client_id,
            ConversationContext.conversationId == conversation_uuid,
        )
    )

    stored = json.dumps({
        "matched_intents": state.matched_intents or [],
        "last_search_context": state.last_search_context,
    }, ensure_ascii=False, default=str)

    if context is None:
        context = ConversationContext(
            clientId=client_id,
            conversationId=conversation_uuid,
            pendingClarification=state.pending_clarification,
            entity=state.entity,
            matchedIntentsJson=stored,
            originalMessage=state.original_message,
        )
        db.add(context)
    else:
        context.pendingClarification = state.pending_clarification
        context.entity = state.entity
        context.matchedIntentsJson = stored
        context.originalMessage = state.original_message
        context.updatedAt = datetime.now(timezone.utc).replace(tzinfo=None)

    db.flush()


def clear_persistent_state(
    db: Session,
    client_id: uuid.UUID,
    conversation_id: str,
) -> None:
    """Delete clarification and listing context for a conversation."""
    try:
        conversation_uuid = uuid.UUID(conversation_id)
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid conversation ID")

    context = db.scalar(
        select(ConversationContext).where(
            ConversationContext.clientId == client_id,
            ConversationContext.conversationId == conversation_uuid,
        )
    )
    if context is not None:
        db.delete(context)
        db.flush()
