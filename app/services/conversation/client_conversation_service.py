


from sqlalchemy.orm import Session

from app.models import Message

from app.services.intelligence.config_loader import load_client_config

from app.services.conversation.conversation_service import (
    process_conversation_message
)

from app.services.identity.identity_service import (
    resolve_identity_and_conversation
)


def process_authenticated_client_message(
    authenticated_client: dict,
    conversation_id: str | None,
    user_message: str,
    db: Session,
    external_user_id: str | None = None,
    visitor_session_token: str | None = None,
    source_channel: str = "TEXT",
) -> dict:
    """
    Resolve the client-specific identity and conversation,
    process the message, and persist the conversation messages.

    The database transaction is committed only after processing
    and message persistence succeed.
    """

    if not isinstance(authenticated_client, dict):
        raise ValueError("Invalid authenticated client")

    client_name = authenticated_client.get("client_name")

    if not isinstance(client_name, str) or not client_name.strip():
        raise ValueError("Authenticated client name is missing")

    if not user_message or not user_message.strip():
        raise ValueError("User message cannot be empty")

    try:
        # 1. Resolve registered user or anonymous visitor.
        identity = resolve_identity_and_conversation(
            db=db,
            authenticated_client=authenticated_client,
            conversation_id=conversation_id,
            external_user_id=external_user_id,
            visitor_session_token=visitor_session_token,
            source_channel=source_channel,
            # source_channel="TEXT",
        )

        conversation = identity["conversation"]
        resolved_conversation_id = identity["conversation_id"]

        # 2. Load the authenticated client's intelligence config.
        config = load_client_config(client_name)

        # 3. Process using the existing conversation pipeline.

        result = process_conversation_message(
    client_name=client_name,
    conversation_id=resolved_conversation_id,
    user_message=user_message,
    config=config,
    db=db,
    client_id=identity["client_id"],
)

        # 4. Persist the user's message.
        db.add(
            Message(
                clientId=identity["client_id"],
                conversationId=conversation.conversationId,
                role="USER",
                messageType="TEXT",
                content=user_message,
            )
        )

        # 5. Persist the assistant response when one is available.
        assistant_message = result.get("message")

        if assistant_message:
            db.add(
                Message(
                    clientId=identity["client_id"],
                    conversationId=conversation.conversationId,
                    role="ASSISTANT",
                    messageType="TEXT",
                    content=assistant_message,
                )
            )

        # 6. Commit identity, conversation, and messages together.
        db.commit()

        # 7. Return the resolved conversation and visitor token.
        result["conversation_id"] = resolved_conversation_id
        result["visitor_session_token"] = identity[
            "visitor_session_token"
        ]

        return result

    except Exception:
        db.rollback()
        raise
