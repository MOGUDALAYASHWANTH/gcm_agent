import hashlib
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User
from app.models.visitor import Visitor
from app.models.visitor_session import VisitorSession


def _utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _visitor_token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode("utf-8")).digest()


def resolve_history_owner(
    db: Session,
    client_id: UUID | str,
    external_user_id: str | None = None,
    visitor_session_token: str | None = None,
) -> dict:
    """Resolve an existing history owner without creating users or visitors."""
    try:
        client_uuid = UUID(str(client_id))
    except (ValueError, TypeError, AttributeError) as exc:
        raise ValueError("Invalid authenticated client ID") from exc

    if external_user_id and visitor_session_token:
        raise ValueError("Provide either external_user_id or visitor session token, not both.")

    if external_user_id:
        external_user_id = external_user_id.strip()
        if not external_user_id:
            raise ValueError("External user ID cannot be empty.")

        user = db.scalar(
            select(User).where(
                User.clientId == client_uuid,
                User.externalUserId == external_user_id,
                User.isActive.is_(True),
            )
        )
        if user is None:
            return {"client_id": client_uuid, "user_id": None, "visitor_id": None}
        return {
            "client_id": client_uuid,
            "user_id": user.userId,
            "visitor_id": None,
        }

    if visitor_session_token:
        token = visitor_session_token.strip()
        if not token:
            raise ValueError("Visitor session token cannot be empty.")

        session = db.scalar(
            select(VisitorSession).where(
                VisitorSession.clientId == client_uuid,
                VisitorSession.sessionTokenHash == _visitor_token_hash(token),
                VisitorSession.isActive.is_(True),
                VisitorSession.expiresAt > _utc_now_naive(),
            )
        )
        if session is None:
            raise ValueError("Invalid or expired visitor session.")

        visitor = db.scalar(
            select(Visitor).where(
                Visitor.clientId == client_uuid,
                Visitor.visitorId == session.visitorId,
                Visitor.isActive.is_(True),
            )
        )
        if visitor is None:
            raise ValueError("Visitor is inactive or unavailable.")

        session.lastActivityAt = _utc_now_naive()
        visitor.lastSeenAt = _utc_now_naive()
        return {
            "client_id": client_uuid,
            "user_id": None,
            "visitor_id": visitor.visitorId,
        }

    raise ValueError("History identity is required.")


def list_user_conversations(
    db: Session,
    owner: dict,
    limit: int = 50,
) -> list[dict]:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    query = select(Conversation).where(
        Conversation.clientId == owner["client_id"]
    )
    if owner["user_id"] is not None:
        query = query.where(
            Conversation.userId == owner["user_id"],
            Conversation.visitorId.is_(None),
        )
    elif owner["visitor_id"] is not None:
        query = query.where(
            Conversation.visitorId == owner["visitor_id"],
            Conversation.userId.is_(None),
        )
    else:
        return []

    conversations = db.execute(
        query.order_by(
            Conversation.lastMessageAt.desc(),
            Conversation.createdAt.desc(),
        ).limit(limit)
    ).scalars().all()

    if not conversations:
        return []

    conversation_ids = [item.conversationId for item in conversations]
    count_rows = db.execute(
        select(
            Message.conversationId,
            func.count(Message.messageId),
        )
        .where(
            Message.clientId == owner["client_id"],
            Message.conversationId.in_(conversation_ids),
        )
        .group_by(Message.conversationId)
    ).all()
    counts = {conversation_id: int(count) for conversation_id, count in count_rows}

    latest_message_ranked = (
        select(
            Message.conversationId.label("conversation_id"),
            Message.content.label("content"),
            func.row_number().over(
                partition_by=Message.conversationId,
                order_by=(Message.createdAt.desc(), Message.messageId.desc()),
            ).label("row_number"),
        )
        .where(
            Message.clientId == owner["client_id"],
            Message.conversationId.in_(conversation_ids),
        )
        .subquery()
    )
    latest_rows = db.execute(
        select(
            latest_message_ranked.c.conversation_id,
            latest_message_ranked.c.content,
        ).where(latest_message_ranked.c.row_number == 1)
    ).all()
    latest_by_conversation = {
        conversation_id: content
        for conversation_id, content in latest_rows
    }

    results = []
    for conversation in conversations:
        preview = latest_by_conversation.get(conversation.conversationId)
        if preview and len(preview) > 180:
            preview = preview[:177] + "..."

        results.append({
            "conversation_id": str(conversation.conversationId),
            "source_channel": conversation.sourceChannel,
            "status": conversation.status,
            "created_at": conversation.createdAt,
            "updated_at": conversation.updatedAt,
            "last_message_at": conversation.lastMessageAt,
            "last_message_preview": preview,
            "message_count": counts.get(conversation.conversationId, 0),
        })

    return results
