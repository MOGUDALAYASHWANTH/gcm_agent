
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message


def get_conversation_history(
    db: Session,
    client_id: UUID | str,
    conversation_id: UUID | str,
    user_id: UUID | str | None = None,
    visitor_id: UUID | str | None = None,
    limit: int = 50,
) -> list[Message]:
    """
    Retrieve conversation messages after validating client and owner.

    Messages are returned in chronological order.
    This function does not commit or modify the database.
    """

    try:
        client_uuid = UUID(str(client_id))
        conversation_uuid = UUID(str(conversation_id))

        user_uuid = UUID(str(user_id)) if user_id is not None else None
        visitor_uuid = (
            UUID(str(visitor_id)) if visitor_id is not None else None
        )
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid identity or conversation ID") from exc

    # Exactly one owner identity must be provided.
    if (user_uuid is None) == (visitor_uuid is None):
        raise ValueError(
            "Provide exactly one of user_id or visitor_id"
        )

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    # Validate that this conversation belongs to this client and owner.
    conversation_query = select(Conversation).where(
        Conversation.clientId == client_uuid,
        Conversation.conversationId == conversation_uuid,
    )

    if user_uuid is not None:
        conversation_query = conversation_query.where(
            Conversation.userId == user_uuid,
            Conversation.visitorId.is_(None),
        )
    else:
        conversation_query = conversation_query.where(
            Conversation.visitorId == visitor_uuid,
            Conversation.userId.is_(None),
        )

    conversation = db.execute(
        conversation_query
    ).scalar_one_or_none()

    if conversation is None:
        raise ValueError("Conversation not found")

    # Retrieve messages belonging to this client and conversation.
    messages_query = (
        select(Message)
        .where(
            Message.clientId == client_uuid,
            Message.conversationId == conversation_uuid,
        )
        .order_by(
            Message.createdAt.asc(),
            Message.messageId.asc(),
        )
        .limit(limit)
    )

    return db.execute(messages_query).scalars().all()
