
import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    User,
    Visitor,
    VisitorSession,
    Conversation,
)


SESSION_TTL_DAYS = 30


def _utc_now() -> datetime:
    """Return UTC time as a naive datetime for SQL Server DATETIME2."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _hash_session_token(token: str) -> bytes:
    """Return SHA-256 hash of the visitor session token."""
    return hashlib.sha256(token.encode("utf-8")).digest()


def _parse_conversation_id(value: str | None) -> uuid.UUID | None:
    if value is None:
        return None

    try:
        return uuid.UUID(value.strip())
    except (ValueError, AttributeError):
        raise ValueError("Invalid conversation ID")


def resolve_identity_and_conversation(
    db: Session,
    authenticated_client: dict,
    conversation_id: str | None = None,
    external_user_id: str | None = None,
    visitor_session_token: str | None = None,
    source_channel: str = "TEXT",
    allow_closed_conversation: bool = False,
) -> dict:
    """
    Resolve the authenticated client's user or visitor identity
    and create or validate its conversation.

    This function flushes changes but does not commit.
    The caller owns the database transaction.
    """

    if not isinstance(authenticated_client, dict):
        raise ValueError("Invalid authenticated client")

    raw_client_id = authenticated_client.get("client_id")

    try:
        client_id = uuid.UUID(str(raw_client_id))
    except (ValueError, TypeError, AttributeError):
        raise ValueError("Invalid authenticated client ID")

    if source_channel not in ("TEXT", "VOICE"):
        raise ValueError("Invalid source channel")

    conversation_uuid = _parse_conversation_id(conversation_id)

    if external_user_id is not None and visitor_session_token is not None:
        raise ValueError(
            "Registered user ID and visitor session token "
            "cannot be used together"
        )

    if external_user_id is not None:
        external_user_id = external_user_id.strip()

        if not external_user_id:
            raise ValueError("External user ID cannot be empty")

    if visitor_session_token is not None:
        visitor_session_token = visitor_session_token.strip()

        if not visitor_session_token:
            raise ValueError("Visitor session token cannot be empty")

    if conversation_uuid and not (
        external_user_id or visitor_session_token
    ):
        raise ValueError(
            "Identity information is required for an existing conversation"
        )

    user_id = None
    visitor_id = None
    new_session_token = None

    now = _utc_now()

    # -------------------------------------------------
    # 1. Registered user identity
    # -------------------------------------------------

    if external_user_id is not None:

        user = db.scalar(
            select(User).where(
                User.clientId == client_id,
                User.externalUserId == external_user_id,
            )
        )

        if user is None:
            user = User(
                clientId=client_id,
                externalUserId=external_user_id,
            )

            db.add(user)
            db.flush()

        elif not user.isActive:
            raise ValueError("Registered user is inactive")

        user_id = user.userId

    # -------------------------------------------------
    # 2. Existing anonymous visitor session
    # -------------------------------------------------

    elif visitor_session_token is not None:

        token_hash = _hash_session_token(visitor_session_token)

        visitor_session = db.scalar(
            select(VisitorSession).where(
                VisitorSession.clientId == client_id,
                VisitorSession.sessionTokenHash == token_hash,
            )
        )

        if (
            visitor_session is None
            or not visitor_session.isActive
            or visitor_session.expiresAt <= now
        ):
            raise ValueError("Invalid or expired visitor session")

        # visitor = db.scalar(
        #     select(Visitor).where(
        #         Visitor.clientId == client_id,
        #         Visitor.visitorId == visitor_session.visitorId,
        #         Visitor.isActive.is_(True),
        #     )
        # )


        visitor = db.scalar(
            select(Visitor).where(
                Visitor.clientId == client_id,
                Visitor.visitorId == visitor_session.visitorId,
                Visitor.isActive == True,
            )
        )

        if visitor is None:
            raise ValueError("Visitor is inactive or unavailable")

        visitor_id = visitor.visitorId

        visitor_session.lastActivityAt = now
        visitor.lastSeenAt = now

    # -------------------------------------------------
    # 3. New anonymous visitor
    # -------------------------------------------------

    else:

        visitor = Visitor(
            clientId=client_id,
        )

        db.add(visitor)
        db.flush()

        visitor_id = visitor.visitorId

        # Generate a secure token.
        new_session_token = secrets.token_urlsafe(32)

        visitor_session = VisitorSession(
            clientId=client_id,
            visitorId=visitor_id,
            sessionTokenHash=_hash_session_token(
                new_session_token
            ),
            expiresAt=now + timedelta(days=SESSION_TTL_DAYS),
        )

        db.add(visitor_session)
        db.flush()

    # -------------------------------------------------
    # 4. Validate existing conversation ownership
    # -------------------------------------------------

    if conversation_uuid is not None:

        conversation = db.scalar(
            select(Conversation).where(
                Conversation.clientId == client_id,
                Conversation.conversationId == conversation_uuid,
                Conversation.userId == user_id
                if user_id is not None
                else Conversation.visitorId == visitor_id,
            )
        )

        if conversation is None:
            raise ValueError(
                "Conversation not found for this identity"
            )

        # if conversation.status != "ACTIVE":
        #     raise ValueError("Conversation is not active")


        if (
            not allow_closed_conversation
            and conversation.status != "ACTIVE"
        ):
            raise ValueError("Conversation is not active")

    # -------------------------------------------------
    # 5. Create a new conversation
    # -------------------------------------------------

    else:

        conversation = Conversation(
            clientId=client_id,
            userId=user_id,
            visitorId=visitor_id,
            sourceChannel=source_channel,
            status="ACTIVE",
        )

        db.add(conversation)
        db.flush()

    return {
        "client_id": client_id,
        "user_id": user_id,
        "visitor_id": visitor_id,
        "conversation": conversation,
        "conversation_id": str(conversation.conversationId),
        "visitor_session_token": new_session_token,
    }
